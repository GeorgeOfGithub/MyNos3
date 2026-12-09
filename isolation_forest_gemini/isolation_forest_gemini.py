"""
Isolation Forest anomaly detection on PCA-reduced NOS3 telemetry.

This merged pipeline implements the Isolation Forest model (thesis section 3.5.1): 
a lightweight, unsupervised ensemble trained strictly on nominal telemetry to flag 
anomalous one-second observations[cite: 4]. 

Key Merged Features:
1. Data Isolation: Fits the model EXCLUSIVELY on nominal baseline data to prevent 
   attacks from contaminating the normal behavioral profile[cite: 4].
2. Dynamic Thresholding: Calculates the tau_99 threshold directly from the 
   99th percentile of the nominal training scores, ensuring a perfect 1% 
   false-positive budget regardless of dataset updates[cite: 5].
3. Comprehensive Export: Outputs the serialized model, a timeline CSV of all 
   anomaly scores, and a robust JSON metadata file for cross-model benchmarking[cite: 4, 5].
"""

import time
import json
import joblib
import os
import pandas as pd
import numpy as np
from datetime import datetime, timezone
import sklearn
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_recall_fscore_support, confusion_matrix, classification_report

def execute_merged_iforest_pipeline(
    data_path="/workspaces/dtu-satellite-supply-chain-NOS3-Draco/features_pca_transformed.csv", 
    output_dir="/workspaces/dtu-satellite-supply-chain-NOS3-Draco/isolation_forest_gemini/"
):
    # ---------------------------------------------------------
    # 1. Data Ingestion & Label Parsing
    # ---------------------------------------------------------
    print(f"Loading PCA features from {data_path}...")
    df = pd.read_csv(data_path, sep=";", decimal=".", low_memory=False)
    
    # Extract the 16 continuous principal components for model input
    feature_cols = [col for col in df.columns if col.startswith("PC")]
    X_full = df[feature_cols].values
    
    # Generate binary ground truth labels from metadata tags (0 = Nominal, 1 = Attack)
    if 'attack_app' in df.columns:
        # Fill NaNs with 'nominal', strip whitespace, and convert to lowercase for safe comparison
        attack_col = df['attack_app'].fillna('nominal').astype(str).str.lower().str.strip()
        y_true = ((attack_col != 'nominal') & (attack_col != '')).astype(int).values
    else:
        y_true = np.zeros(len(df))
        print("Warning: 'attack_app' label column not found. All rows assumed nominal.")

    # ---------------------------------------------------------
    # 2. Strict Nominal Isolation (The Gemini Fix)
    # ---------------------------------------------------------
    nominal_mask = (y_true == 0)
    X_train_nominal = X_full[nominal_mask]

    # ---------------------------------------------------------
    # 3. Model Initialization
    # ---------------------------------------------------------
    print("Initializing Isolation Forest with max_features=1.0...")
    model = IsolationForest(
        n_estimators=100,
        max_samples=256,
        max_features=1.0, 
        random_state=42,
        n_jobs=1
    )

    # ---------------------------------------------------------
    # 4. Training & Benchmarking
    # ---------------------------------------------------------
    print(f"Training on {len(X_train_nominal)} strictly nominal baseline observations...")
    train_start = time.perf_counter()
    model.fit(X_train_nominal)
    train_latency_sec = time.perf_counter() - train_start

    # ---------------------------------------------------------
    # 5. Dynamic Thresholding (The Qwen Fix)
    # ---------------------------------------------------------
    # Calculate scores on the training data to establish the operational boundary
    train_scores = -model.score_samples(X_train_nominal)
    tau_99 = float(np.percentile(train_scores, 99))
    print(f"Dynamic Threshold established at tau_99 = {tau_99:.6f}")

    # ---------------------------------------------------------
    # 6. Inference & Evaluation
    # ---------------------------------------------------------
    print(f"Executing inference on all {len(X_full)} observations...")
    inference_start = time.perf_counter()
    anomaly_scores = -model.score_samples(X_full) 
    inference_latency_total = time.perf_counter() - inference_start
    inference_latency_per_sample_ms = (inference_latency_total / len(X_full)) * 1000

    # Apply threshold
    y_pred = (anomaly_scores > tau_99).astype(int)

    precision, recall, f1, _ = precision_recall_fscore_support(y_true, y_pred, average='binary', zero_division=0)
    conf_matrix = confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist()
    flagged_obs = int(np.sum(y_pred))
    
    # Extract operational tags for breakdown if all data is nominal
    flagged_by_tags = {}
    if "tags" in df.columns:
        breakdown = df.loc[y_pred == 1, "tags"].fillna("(no tag)").value_counts().to_dict()
        flagged_by_tags = {str(k): int(v) for k, v in breakdown.items()}

    # ---------------------------------------------------------
    # 7. Model Size Extraction
    # ---------------------------------------------------------
    # Calculate internal tree nodes across the ensemble
    total_nodes = 0
    for t in model.estimators_:
        tree = getattr(t, "tree_", None)
        if tree is not None:
            total_nodes += int(tree.node_count)
        elif hasattr(t, "values"):
            total_nodes += len(t.values.data)

    # Save model first to read physical disk size
    model_path = os.path.join(output_dir, "isolation_forest_model.joblib")
    joblib.dump(model, model_path)
    model_bytes = os.path.getsize(model_path)

    # ---------------------------------------------------------
    # 8. Artifact Export: Scores CSV
    # ---------------------------------------------------------
    scores_df = pd.DataFrame({
        "@timestamp": df["@timestamp"].values if "@timestamp" in df.columns else np.arange(len(df)),
        "anomaly_score": anomaly_scores,
        "is_anomaly": y_pred
    })
    for col in ["tags", "attack_app"]:
        if col in df.columns:
            scores_df[col] = df[col].values
            
    csv_path = os.path.join(output_dir, "isolation_forest_scores.csv")
    scores_df.to_csv(csv_path, sep=";", index=False)

    # ---------------------------------------------------------
    # 9. Artifact Export: Metadata JSON
    # ---------------------------------------------------------
    metrics = {
        "model": "IsolationForest",
        "generated_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "libraries": {
            "scikit-learn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__
        },
        "input_data": {
            "file": data_path,
            "n_observations": len(X_full),
            "n_features": len(feature_cols),
            "feature_columns": feature_cols
        },
        "hyperparameters": {
            "n_estimators": 100,
            "max_samples": 256,
            "max_features": 1.0,
            "random_state": 42,
            "n_jobs": 1
        },
        "threshold": {
            "convention": "tau_99",
            "value": tau_99,
            "rule": f"anomaly_score > {tau_99}"
        },
        "performance": {
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
            "confusion_matrix": conf_matrix,
            "flagged_observations": flagged_obs,
            "flagged_by_tags": flagged_by_tags
        },
        "benchmarks": {
            "training_latency_sec": train_latency_sec,
            "inference_total_sec": inference_latency_total,
            "inference_per_sample_ms": inference_latency_per_sample_ms
        },
        "model_size": {
            "n_trees": 100,
            "total_nodes": total_nodes,
            "pickled_bytes": model_bytes
        }
    }

    metrics_path = os.path.join(output_dir, "isolation_forest_metadata.json")
    with open(metrics_path, 'w') as f:
        json.dump(metrics, f, indent=4)
    
    # ---------------------------------------------------------
    # 10. Console Reporting
    # ---------------------------------------------------------
    print(f"\nExecution Complete.")
    print(f"Inference Latency: {inference_latency_per_sample_ms:.4f} ms/sample")
    print(f"Model Size: {model_bytes / 1024:.2f} KB ({total_nodes} total nodes)")
    print("\nClassification Report:")
    print(classification_report(y_true, y_pred, target_names=["Nominal", "Attack"], zero_division=0))
    print(f"Artifacts saved:\n  - {model_path}\n  - {csv_path}\n  - {metrics_path}")

if __name__ == "__main__":
    execute_merged_iforest_pipeline()