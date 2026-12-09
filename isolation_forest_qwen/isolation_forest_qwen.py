"""Isolation Forest anomaly detection on PCA-reduced NOS3 telemetry.

Implements the Isolation Forest model (thesis section 3.5.1): a lightweight,
unsupervised ensemble of randomized isolation trees (random feature, random
threshold splits) trained on nominal telemetry to flag anomalous one-second
observations. Chosen for small satellites because it trains and scores in
linear time and uses little memory (Liu, Ting & Zhou, 2008).

Input (resolved relative to this script, so it runs from any cwd):
    ../features_pca_transformed.csv   semicolon-separated; PC1..PC16 (+SPE, meta)

Outputs (written next to this script):
    isolation_forest_scores.csv       per-timestamp anomaly score + anomaly flag
    isolation_forest_metadata.json    hyperparameters, threshold, latency, size
    isolation_forest_model.joblib     the trained model (reusable artifact)
    isolation_forest_scores.png       score timeline (drawn by create_figure.py,
                                      called automatically at the end of the run)

Feature set: PC1..PC16 only (16-D), per the thesis: "the 16-dimensional
coordinate representation ... provides the input structure for training the
unsupervised anomaly detection models."

Threshold semantics:
    tau_99 is a data-dependent quantile (99th percentile of the training
    scores), i.e. a 1% false-positive budget. On nominal data the flagged
    rows are the expected false positives, not detected attacks (on this
    dataset they all correspond to tagged operational events). On attack
    data the same tau is the operating point, with attack scores expected
    well above it.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn import __version__ as sklearn_version
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.normpath(os.path.join(SCRIPT_DIR, "..", "features_pca_transformed.csv"))
OUTPUT_SCORES_CSV = os.path.join(SCRIPT_DIR, "isolation_forest_scores.csv")
OUTPUT_METADATA_JSON = os.path.join(SCRIPT_DIR, "isolation_forest_metadata.json")
OUTPUT_MODEL_JOBLIB = os.path.join(SCRIPT_DIR, "isolation_forest_model.joblib")

# ---------------------------------------------------------------------------
# Model configuration (lightweight / edge-friendly, per thesis objectives)
# ---------------------------------------------------------------------------
N_ESTIMATORS = 100      # forest size: lightest sensible ensemble
MAX_SAMPLES = 256       # sub-sample per tree (sklearn default)
MAX_FEATURES = 1.0      # all features available at each split (float = 1.0 * n_features; sklearn default)
RANDOM_STATE = 42       # fixed for reproducibility
N_JOBS = 1              # single-threaded: reflects edge-deployment conditions
TAU_PERCENTILE = 99     # threshold: flag scores above the 99th percentile (tau_99)

META_COLS = ["@timestamp", "attack_app", "tags"]
EXCLUDE_FROM_FEATURES = ["spe_reconstruction_error"]  # keep input strictly 16-D PC space


def load_data(path):
    """Load the PCA-transformed telemetry; split meta columns from features."""
    if not os.path.exists(path):
        print(f"Error: Could not find '{path}'.")
        print("Run the PCA pipeline (pca_reduction.py) first, or check the input path.")
        sys.exit(1)

    print(f"Loading PCA-transformed telemetry from '{path}'...")
    df = pd.read_csv(path, sep=";", low_memory=False)

    meta_cols = [c for c in META_COLS if c in df.columns]
    feature_cols = [
        c for c in df.columns
        if c not in meta_cols and c not in EXCLUDE_FROM_FEATURES
    ]
    if len(feature_cols) == 0:
        print("Error: no principal-component feature columns found in input.")
        sys.exit(1)

    X = df[feature_cols].to_numpy(dtype=np.float64)
    if not np.all(np.isfinite(X)):
        print("Error: non-finite values found in the feature matrix.")
        sys.exit(1)

    span = ""
    if "@timestamp" in df.columns:
        span = f", {df['@timestamp'].iloc[0]} .. {df['@timestamp'].iloc[-1]}"
    print(f"Loaded {X.shape[0]} one-second observations x {X.shape[1]} features{span}.")
    return df, meta_cols, feature_cols, X


def compute_nominal_mask(df):
    """Binary ground truth from attack_app: True = nominal, False = attack.

    A row is an attack iff its attack_app cell is non-empty (after strip);
    a missing column means every row is nominal. Mirrors the truth
    convention used in evaluate() and the metadata performance block.
    """
    if "attack_app" in df.columns:
        is_attack = (
            df["attack_app"].fillna("").astype(str).str.strip() != ""
        ).to_numpy()
    else:
        is_attack = np.zeros(len(df), dtype=bool)
    return ~is_attack


def train_and_score(X, nominal_mask):
    """Train the Isolation Forest on the nominal baseline; score every row.

    Training uses only nominal rows (never fit on labeled attacks - the
    Gemini convention, strictly safer in general). Scoring is applied to
    the full observation set so injected attacks are also scored. On this
    all-nominal dataset the two sets coincide, so behavior is unchanged.

    Returns (model, anomaly_score, train_ms, inference_ms) where a HIGHER
    anomaly_score means MORE anomalous (sklearn score_samples negated).
    """
    X_train = X[nominal_mask]
    print(
        f"\nTraining IsolationForest(n_estimators={N_ESTIMATORS}, "
        f"max_samples={MAX_SAMPLES}, max_features={MAX_FEATURES}, "
        f"random_state={RANDOM_STATE}, n_jobs={N_JOBS}) "
        f"on {len(X_train)} nominal rows..."
    )
    t0 = time.perf_counter()
    model = IsolationForest(
        n_estimators=N_ESTIMATORS,
        max_samples=MAX_SAMPLES,
        max_features=MAX_FEATURES,
        random_state=RANDOM_STATE,
        n_jobs=N_JOBS,
    ).fit(X_train)
    train_ms = (time.perf_counter() - t0) * 1e3
    print(f"Training complete in {train_ms:.1f} ms.")

    t0 = time.perf_counter()
    anomaly_score = -model.score_samples(X)  # higher = more anomalous
    inference_ms = (time.perf_counter() - t0) * 1e3
    print(
        f"Scored all {len(X)} observations in {inference_ms:.1f} ms "
        f"({inference_ms / len(X):.4f} ms/sample)."
    )
    return model, anomaly_score, train_ms, inference_ms


def set_threshold(anomaly_score):
    """tau = TAU_PERCENTILE-th percentile of training scores (tau_99 convention)."""
    tau = float(np.percentile(anomaly_score, TAU_PERCENTILE))
    is_anomaly = anomaly_score > tau
    n_flag = int(is_anomaly.sum())
    print(f"\nThreshold tau_{TAU_PERCENTILE} = {tau:.6f}")
    print(
        f"Flagged {n_flag} / {len(is_anomaly)} observations "
        f"({100.0 * n_flag / len(is_anomaly):.2f}%) as anomalous."
    )
    return tau, is_anomaly


def evaluate(df, is_anomaly):
    """Precision/recall/F1 when attack labels exist; otherwise tag breakdown."""
    result = {}
    if "attack_app" in df.columns:
        truth = (df["attack_app"].fillna("").astype(str).str.strip() != "").to_numpy()
        if truth.any():
            tp = int((truth & is_anomaly).sum())
            fp = int((~truth & is_anomaly).sum())
            fn = int((truth & ~is_anomaly).sum())
            tn = int((~truth & ~is_anomaly).sum())
            precision = tp / (tp + fp) if (tp + fp) else float("nan")
            recall = tp / (tp + fn) if (tp + fn) else float("nan")
            f1 = (
                2 * precision * recall / (precision + recall)
                if (precision + recall)
                else float("nan")
            )
            print(f"\nAttack-labeled rows: TP={tp} FP={fp} FN={fn} TN={tn}")
            print(f"Precision={precision:.4f}  Recall={recall:.4f}  F1={f1:.4f}")
            print("\nClassification report:")
            print(
                classification_report(
                    truth.astype(int), is_anomaly.astype(int),
                    target_names=["Nominal", "Attack"], zero_division=0,
                )
            )
            result = {
                "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "precision": precision, "recall": recall, "f1": f1,
            }
        else:
            print("\nNo attack-labeled rows present (all rows nominal) -")
            print("reporting the flag breakdown by operational tags instead.")
    if "tags" in df.columns:
        breakdown = (
            df.loc[is_anomaly, "tags"].fillna("(no tag)").value_counts().to_dict()
        )
        if breakdown:
            print(
                "Flagged rows by tags: "
                + ", ".join(f"{k}: {v}" for k, v in breakdown.items())
            )
        result["flagged_by_tags"] = {str(k): int(v) for k, v in breakdown.items()}
    return result


def save_outputs(df, feature_cols, X, anomaly_score, tau, is_anomaly, model,
                 train_ms, inference_ms):
    """Write the scored CSV, persist the model, and write metadata."""
    # --- 1) per-observation scores -----------------------------------------
    out = pd.DataFrame(
        {
            "@timestamp": (
                df["@timestamp"].values if "@timestamp" in df.columns
                else np.arange(len(df))
            ),
            "anomaly_score": anomaly_score,
            "is_anomaly": is_anomaly.astype(int),
        }
    )
    for c in ("tags", "attack_app"):
        if c in df.columns:
            out[c] = df[c].values
    out.to_csv(OUTPUT_SCORES_CSV, sep=";", index=False)
    print(f"\nPer-observation scores saved to '{OUTPUT_SCORES_CSV}'.")

    # --- 2) reproducibility metadata ---------------------------------------
    # Structure mirrors isolation_forest_gemini/isolation_forest_metadata.json
    # so the two agents' outputs compare field for field.
    n_nodes = 0
    for t in model.estimators_:
        tree = getattr(t, "tree_", None)          # sklearn >= 1.5 (ExtraTreeRegressor)
        if tree is not None:
            n_nodes += int(tree.node_count)
        elif hasattr(t, "values"):                # legacy _IsolationTree layout
            n_nodes += len(t.values.data)

    # Persist the trained model (reusable artifact) and measure its real
    # on-disk size - the same method as the Gemini reference, so the two
    # `pickled_bytes` fields are directly comparable.
    joblib.dump(model, OUTPUT_MODEL_JOBLIB)
    model_bytes = os.path.getsize(OUTPUT_MODEL_JOBLIB)

    # performance: ground truth = attack_app labels. This dataset carries no
    # labeled attacks (all rows nominal), so TP = FN = 0 and precision/recall/
    # F1 are 0.0 by construction - the same convention as the Gemini reference.
    if "attack_app" in df.columns:
        attack = (df["attack_app"].fillna("").astype(str).str.strip() != "").to_numpy()
    else:
        attack = np.zeros(len(df), dtype=bool)
    y_true = attack.astype(int)
    y_pred = is_anomaly.astype(int)
    confusion = confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist()
    precision = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))

    metadata = {
        "model": "IsolationForest",
        "generated_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "libraries": {
            "scikit-learn": sklearn_version,
            "pandas": pd.__version__,
            "numpy": np.__version__,
        },
        "input_data": {
            "file": os.path.abspath(INPUT_FILE),
            "n_observations": int(X.shape[0]),
            "n_features": int(X.shape[1]),
            "feature_columns": feature_cols,
        },
        "hyperparameters": {
            "n_estimators": N_ESTIMATORS,
            "max_samples": MAX_SAMPLES,
            "max_features": MAX_FEATURES,
            "random_state": RANDOM_STATE,
            "n_jobs": N_JOBS,
        },
        "threshold": {
            "convention": f"tau_{TAU_PERCENTILE}",
            "value": tau,
            "rule": f"anomaly_score > {tau}",
        },
        "performance": {
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
            "confusion_matrix": confusion,
            "flagged_observations": int(is_anomaly.sum()),
        },
        "benchmarks": {
            "training_latency_sec": train_ms / 1e3,
            "inference_total_sec": inference_ms / 1e3,
            "inference_per_sample_ms": inference_ms / len(X),
        },
        "model_size": {
            "n_trees": N_ESTIMATORS,
            "total_nodes": int(n_nodes),
            "pickled_bytes": int(model_bytes),
        },
    }
    with open(OUTPUT_METADATA_JSON, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=4)
    print(f"Metadata saved to '{OUTPUT_METADATA_JSON}'.")


def run_isolation_forest_pipeline():
    df, meta_cols, feature_cols, X = load_data(INPUT_FILE)
    nominal_mask = compute_nominal_mask(df)
    model, anomaly_score, train_ms, inference_ms = train_and_score(X, nominal_mask)
    tau, is_anomaly = set_threshold(anomaly_score)
    evaluate(df, is_anomaly)  # console report: flagged rows by operational tags
    save_outputs(
        df, feature_cols, X, anomaly_score, tau, is_anomaly,
        model, train_ms, inference_ms,
    )

    # --- figure: separate module (create_figure.py) --------------------------
    import create_figure
    create_figure.create_figure()

    print("\nDone.")


if __name__ == "__main__":
    run_isolation_forest_pipeline()
