import argparse
import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")  # Safe for headless Dev Containers / WSL2 (avoids Qt xcb errors)
import matplotlib.pyplot as plt
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_METADATA_JSON = os.path.join(SCRIPT_DIR, "pca_metadata.json")
DEFAULT_OUTPUT_PNG = os.path.join(SCRIPT_DIR, "pca_variance_spectrum.png")
DEFAULT_THRESHOLD_PCT = 95.0
DEFAULT_TRAILING_PCS = 2  # Extra PCs shown past cutoff if full spectrum is available


def plot_pca_variance(
    metadata_path: str = DEFAULT_METADATA_JSON,
    output_path: str = DEFAULT_OUTPUT_PNG,
    threshold_pct: float = DEFAULT_THRESHOLD_PCT,
    trailing_pcs: int = DEFAULT_TRAILING_PCS,
):
    if not os.path.exists(metadata_path):
        print(f"Error: Could not find '{metadata_path}'. Run 4_pca_reduction.py first.")
        sys.exit(1)

    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    # Prefer full spectrum if saved; otherwise plot all retained components
    if "full_explained_variance_ratio" in metadata and metadata["full_explained_variance_ratio"]:
        raw_evr = np.asarray(metadata["full_explained_variance_ratio"], dtype=np.float64)
        has_full_spectrum = True
    elif "explained_variance_ratio" in metadata and metadata["explained_variance_ratio"]:
        raw_evr = np.asarray(metadata["explained_variance_ratio"], dtype=np.float64)
        has_full_spectrum = False
    else:
        print(f"Error: No 'explained_variance_ratio' found in '{metadata_path}'.")
        sys.exit(1)

    # Convert ratios [0, 1] to percentages [0, 100]
    individual_all = raw_evr * 100.0 if np.sum(raw_evr) <= 1.01 else raw_evr
    cumulative_all = np.cumsum(individual_all)

    # Determine selected cutoff component k
    k_selected = metadata.get("n_components_selected")
    if k_selected is None:
        reached = np.where(cumulative_all >= threshold_pct)[0]
        k_selected = int(reached[0] + 1) if len(reached) > 0 else len(individual_all)
    else:
        k_selected = int(k_selected)

    # Show up to k + trailing_pcs when full spectrum is present, else all stored PCs
    n_plot = (
        min(len(individual_all), k_selected + max(0, trailing_pcs))
        if has_full_spectrum
        else len(individual_all)
    )

    pc_indices = np.arange(1, n_plot + 1)
    individual_variance = individual_all[:n_plot]
    cumulative_variance = cumulative_all[:n_plot]
    cutoff_val = float(cumulative_variance[k_selected - 1])
    n_orig = metadata.get("n_original_features")

    # Dynamically widen figure slightly if many PCs are retained
    fig_width = max(8.5, min(13.0, 0.38 * n_plot + 1.8))
    fig, ax1 = plt.subplots(figsize=(fig_width, 4.8), dpi=300)

    bar_color = "#1f4e79"     # Deep slate blue
    line_color = "#c00000"    # Crimson red
    thresh_color = "#385723"  # Forest green

    # Bar plot: Individual explained variance per PC
    ax1.bar(
        pc_indices,
        individual_variance,
        color=bar_color,
        alpha=0.85,
        width=0.6,
        edgecolor="black",
        linewidth=0.8,
        label="Individual Explained Variance",
    )
    ax1.set_xlabel("Principal Component Index", fontsize=11, fontweight="bold", labelpad=8)
    ax1.set_ylabel("Individual Explained Variance (%)", fontsize=11, fontweight="bold", color=bar_color)
    ax1.tick_params(axis="y", labelcolor=bar_color)
    ax1.set_xticks(pc_indices)
    ax1.set_xticklabels([f"PC{i:02d}" for i in pc_indices], rotation=45, ha="right", fontsize=9)

    y_top = max(30.0, math.ceil((float(np.max(individual_variance)) + 4.0) / 5.0) * 5.0)
    ax1.set_ylim(0, y_top)
    ax1.grid(axis="y", linestyle=":", alpha=0.6)

    # Line plot: Cumulative explained variance on twin secondary axis
    ax2 = ax1.twinx()
    ax2.plot(
        pc_indices,
        cumulative_variance,
        color=line_color,
        marker="o",
        linewidth=2.0,
        markersize=5,
        label="Cumulative Explained Variance",
    )
    ax2.set_ylabel("Cumulative Explained Variance (%)", fontsize=11, fontweight="bold", color=line_color)
    ax2.tick_params(axis="y", labelcolor=line_color)
    ax2.set_ylim(0, 105)
    ax2.grid(False)

    # Retention threshold line & dynamic cutoff indicator
    ax2.axhline(
        threshold_pct,
        color=thresh_color,
        linestyle="--",
        linewidth=1.5,
        label=f"{threshold_pct:g}% Retention Threshold",
    )
    ax2.axvline(k_selected, color="gray", linestyle=":", linewidth=1.2, alpha=0.8)
    ax2.scatter(
        k_selected,
        cutoff_val,
        color="darkred",
        s=65,
        zorder=5,
        label=f"Cutoff: PC{k_selected:02d} ({cutoff_val:.2f}%)",
    )

    # Consolidated legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="center right", frameon=True, framealpha=0.95)

    title = "Explained Variance Spectrum across Dynamic Telemetry Channels"
    if n_orig is not None:
        title += f" ({n_orig} -> {k_selected} PCs)"
    plt.title(title, fontsize=12, fontweight="bold", pad=12)
    plt.tight_layout()

    plt.savefig(output_path, bbox_inches="tight")
    plt.close(fig)
    print(
        f"Saved PCA spectrum figure to '{output_path}' "
        f"(plotted {n_plot} PCs; cutoff at PC{k_selected:02d} = {cutoff_val:.2f}%)."
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="Plot PCA explained variance spectrum dynamically from pca_metadata.json."
    )
    parser.add_argument(
        "--metadata", default=DEFAULT_METADATA_JSON, help="Path to pca_metadata.json"
    )
    parser.add_argument(
        "--output", default=DEFAULT_OUTPUT_PNG, help="Output PNG path"
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD_PCT,
        help="Variance retention threshold in percent (default: 95.0)",
    )
    parser.add_argument(
        "--trailing-pcs",
        type=int,
        default=DEFAULT_TRAILING_PCS,
        help="Extra PCs to display after cutoff if full spectrum is in metadata (default: 2)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    plot_pca_variance(
        metadata_path=args.metadata,
        output_path=args.output,
        threshold_pct=args.threshold,
        trailing_pcs=args.trailing_pcs,
    )