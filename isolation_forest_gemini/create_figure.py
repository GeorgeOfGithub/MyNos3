import os
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

def create_figure(
    scores_csv="/workspaces/dtu-satellite-supply-chain-NOS3-Draco/isolation_forest_gemini/isolation_forest_scores.csv",
    metadata_json="/workspaces/dtu-satellite-supply-chain-NOS3-Draco/isolation_forest_gemini/isolation_forest_metadata.json",
    output_image="/workspaces/dtu-satellite-supply-chain-NOS3-Draco/isolation_forest_gemini/isolation_forest_results.png"
):
    # 1. Load actual outputs and parameters from metadata
    print(f"Loading metadata from {metadata_json}...")
    with open(metadata_json, 'r') as f:
        metadata = json.load(f)
    
    tau_99 = metadata["threshold"]["value"]
    num_anomalies = metadata["performance"]["flagged_observations"]
    
    # Extract structural details for the dynamic title
    n_trees = metadata["hyperparameters"]["n_estimators"]
    n_features = metadata["input_data"]["n_features"]
    
    # 2. Load the pre-computed anomaly scores
    print(f"Loading scores from {scores_csv}...")
    df = pd.read_csv(scores_csv, sep=";")
    
    if "@timestamp" in df.columns:
        timestamps = pd.to_datetime(df["@timestamp"])
    else:
        timestamps = np.arange(len(df))
        
    scores = df["anomaly_score"].values
    anomalies_mask = df["is_anomaly"].values == 1

    # 3. Plotting
    print("Generating plot...")
    fig, ax = plt.subplots(figsize=(14, 5), dpi=300)
    
    ax.plot(timestamps, scores, color='#2b5c8f', linewidth=0.8, label='anomaly score')
    ax.axhline(tau_99, color='#d62728', linestyle='--', linewidth=1.2, alpha=0.7, label=f'threshold tau_99 = {tau_99:.3f}')
    ax.scatter(timestamps[anomalies_mask], scores[anomalies_mask], color='#d62728', s=15, zorder=5, label=f'flagged anomalous (n={num_anomalies})')
    
    # 4. Formatting with Dynamic Title
    dynamic_title = f"Isolation Forest anomaly scores on nominal NOS3 telemetry ({n_trees} trees, {n_features} PCA input)"
    ax.set_title(dynamic_title, fontsize=12, fontweight='bold', pad=12)
    ax.set_xlabel("Time (UTC)", fontsize=10)
    ax.set_ylabel("Isolation Forest anomaly score", fontsize=10)
    
    if "@timestamp" in df.columns:
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        plt.xticks(rotation=30, ha='right')
    
    ax.grid(True, linestyle='-', alpha=0.4, color='#e0e0e0')
    ax.legend(loc='upper right', frameon=True, framealpha=0.95)
    
    plt.tight_layout()
    plt.savefig(output_image, bbox_inches='tight')
    plt.close()
    
    print(f"Plot saved successfully to {output_image}")

if __name__ == "__main__":
    create_figure()