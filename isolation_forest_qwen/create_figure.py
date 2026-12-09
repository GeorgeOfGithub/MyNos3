import os
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# Resolve all paths relative to this file so the figure always uses its own
# folder's scores + metadata (not a hardcoded sibling folder) and works from
# any cwd. Previously the defaults pointed at isolation_forest_gemini/, which
# made the Qwen run plot Gemini data.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def create_figure(
    scores_csv=os.path.join(SCRIPT_DIR, "isolation_forest_scores.csv"),
    metadata_json=os.path.join(SCRIPT_DIR, "isolation_forest_metadata.json"),
    output_image=os.path.join(SCRIPT_DIR, "isolation_forest_scores.png"),
):
    # 1. Load the dynamic threshold from metadata
    print(f"Loading metadata from {metadata_json}...")
    with open(metadata_json, 'r') as f:
        metadata = json.load(f)

    tau_99 = metadata["threshold"]["value"]
    num_anomalies = metadata["performance"]["flagged_observations"]

    # 2. Load the pre-computed anomaly scores
    print(f"Loading scores from {scores_csv}...")
    df = pd.read_csv(scores_csv, sep=";")

    # Parse timestamps if available
    if "@timestamp" in df.columns:
        timestamps = pd.to_datetime(df["@timestamp"])
    else:
        timestamps = np.arange(len(df))

    scores = df["anomaly_score"].values
    anomalies_mask = df["is_anomaly"].values == 1

    # 3. Plotting
    print("Generating plot...")
    fig, ax = plt.subplots(figsize=(14, 5), dpi=300)

    # Plot the continuous anomaly score
    ax.plot(timestamps, scores, color='#2b5c8f', linewidth=0.8, label='anomaly score')

    # Plot the threshold line
    ax.axhline(tau_99, color='#d62728', linestyle='--', linewidth=1.2, alpha=0.7, label=f'threshold tau_99 = {tau_99:.3f}')

    # Plot the flagged anomalies (red dots)
    ax.scatter(timestamps[anomalies_mask], scores[anomalies_mask], color='#d62728', s=15, zorder=5, label=f'flagged anomalous (n={num_anomalies})')

    # 4. Formatting
    ax.set_title("Isolation Forest anomaly scores on nominal NOS3 telemetry (100 trees, 16-D PCA input)", fontsize=12, fontweight='bold', pad=12)
    ax.set_xlabel("Time (UTC)", fontsize=10)
    ax.set_ylabel("Isolation Forest anomaly score", fontsize=10)

    # Format x-axis to match the reference image (Day HH:MM)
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
