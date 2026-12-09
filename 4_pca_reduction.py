import json
import os
import sys
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

INPUT_FILE = "features_standardized.csv"
OUTPUT_PCA_CSV = "features_pca_transformed.csv"
OUTPUT_PCA_MODEL = "pca_metadata.json"

VARIANCE_THRESHOLD = 0.95  # Target: 95% explained variance retention


def run_pca_pipeline():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: Could not find '{INPUT_FILE}'. Run standardization first.")
        sys.exit(1)

    print(f"Loading standardized features from '{INPUT_FILE}'...")
    df = pd.read_csv(INPUT_FILE, sep=";", decimal=".", low_memory=False)

    # 1. Separate timestamp and evaluation tags from the standardized matrix
    meta_cols = [c for c in ["@timestamp", "attack_app", "tags"] if c in df.columns]
    feature_cols = [c for c in df.columns if c not in meta_cols]

    print(f"Loaded {len(feature_cols)} standardized dynamic channels.")
    X = df[feature_cols].to_numpy(dtype=np.float64)

    # 2. Fit full-spectrum PCA to compute eigenvalues and cumulative explained variance
    pca_full = PCA()
    pca_full.fit(X)

    cumulative_variance = np.cumsum(pca_full.explained_variance_ratio_)
    k_components = int(np.argmax(cumulative_variance >= VARIANCE_THRESHOLD) + 1)
    retained_var = float(cumulative_variance[k_components - 1])

    print("\n--- Variance Retention Spectrum ---")
    for i, (evr, cum_evr) in enumerate(
        zip(pca_full.explained_variance_ratio_, cumulative_variance), 1
    ):
        marker = " <== [Cutoff: >= 95%]" if i == k_components else ""
        print(f"  PC{i:02d}: {evr*100:6.2f}% (Cumulative: {cum_evr*100:6.2f}%){marker}")
        if i == k_components + 2:
            break

    print(
        f"\nSelected {k_components} principal components "
        f"(captures {retained_var*100:.2f}% of total variance, target >= {VARIANCE_THRESHOLD*100:.0f}%)."
    )

    # 3. Fit target PCA and project into lower-dimensional subspace
    pca = PCA(n_components=k_components)
    X_pca = pca.fit_transform(X)

    # 4. Compute Reconstruction Error (Squared Prediction Error / Q-statistic)
    # Serves as baseline anomaly score: ||X - X_reconstructed||^2
    X_reconstructed = pca.inverse_transform(X_pca)
    spe_residual = np.sum((X - X_reconstructed) ** 2, axis=1)

    # 5. Export metadata and component loadings for reproducibility
    pca_metadata = {
        "input_features": feature_cols,
        "n_original_features": len(feature_cols),
        "n_components_selected": k_components,
        "explained_variance_ratio": pca.explained_variance_ratio_.tolist(),
        "total_variance_explained": retained_var,
        "singular_values": pca.singular_values_.tolist(),
        "full_explained_variance_ratio": pca_full.explained_variance_ratio_.tolist(),
        "components_loadings": pca.components_.tolist(),  # (k x d) projection matrix
    }

    with open(OUTPUT_PCA_MODEL, "w", encoding="utf-8") as f:
        json.dump(pca_metadata, f, indent=4)
    print(f"Saved PCA metadata and projection matrix to '{OUTPUT_PCA_MODEL}'.")

    # 6. Format and export the transformed dataset
    pca_col_names = [f"PC{i+1}" for i in range(k_components)]
    df_transformed = pd.DataFrame(X_pca, columns=pca_col_names)
    df_transformed["spe_reconstruction_error"] = spe_residual

    # Preserve timestamps and attack markers for evaluation
    for col in meta_cols:
        df_transformed[col] = df[col].values

    # Place timestamp first if present
    if "@timestamp" in df_transformed.columns:
        ts = df_transformed.pop("@timestamp")
        df_transformed.insert(0, "@timestamp", ts)

    df_transformed.to_csv(OUTPUT_PCA_CSV, sep=";", index=False)
    print(f"Transformed PCA dataset saved to '{OUTPUT_PCA_CSV}'.")
    print(f"Final transformed matrix shape: {df_transformed.shape}")


if __name__ == "__main__":
    run_pca_pipeline()