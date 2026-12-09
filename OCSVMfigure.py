import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np


def draw_autoencoder_architecture():
    # Layer definitions: (Layer Name, Number of Units, Color, Display Subsample Count)
    layers = [
        {"name": "Input Layer\n$z_{PCA}$ (16-D)", "n": 16, "color": "#2b5c8f"},
        {"name": "Encoder Hidden\n$h_1$ (10-D)", "n": 10, "color": "#4a90e2"},
        {
            "name": "Latent Bottleneck\n$z$ (6-D)",
            "n": 6,
            "color": "#d9534f",
        },  # Bottleneck highlight
        {"name": "Decoder Hidden\n$h_2$ (10-D)", "n": 10, "color": "#4a90e2"},
        {"name": "Output Layer\n$\\hat{z}_{PCA}$ (16-D)", "n": 16, "color": "#2b5c8f"},
    ]

    fig, ax = plt.subplots(figsize=(13, 7), dpi=300)
    ax.set_xlim(-0.5, 5.5)
    ax.set_ylim(-0.8, 1.2)
    ax.axis("off")

    layer_x = [0.5, 1.7, 2.7, 3.7, 4.7]
    node_coords = []

    # Calculate coordinates for each node in each layer
    for idx, layer in enumerate(layers):
        n_nodes = layer["n"]
        # Normalize vertical spacing based on layer height
        y_positions = np.linspace(-0.5, 0.7, n_nodes)
        coords = [(layer_x[idx], y) for y in y_positions]
        node_coords.append(coords)

    # 1. Draw Inter-layer Synaptic Connections (Subsampled for visual clarity)
    for l in range(len(layers) - 1):
        for x1, y1 in node_coords[l]:
            for x2, y2 in node_coords[l + 1]:
                # Draw subtle, thin connection lines
                ax.plot(
                    [x1, x2],
                    [y1, y2],
                    color="#b0bec5",
                    alpha=0.18,
                    linewidth=0.6,
                    zorder=1,
                )

    # 2. Draw Nodes (Neurons)
    radius = 0.028
    for l, coords in enumerate(node_coords):
        for x, y in coords:
            circle = plt.Circle(
                (x, y),
                radius=radius,
                facecolor=layers[l]["color"],
                edgecolor="#1a252f",
                linewidth=1.2,
                zorder=3,
            )
            ax.add_patch(circle)

        # Layer title above
        ax.text(
            layer_x[l],
            0.85,
            layers[l]["name"],
            ha="center",
            va="center",
            fontsize=10.5,
            fontweight="bold",
            color="#1c2833",
        )

    # 3. Add Architectural Envelopes & Stage Brackets
    # Encoder Box
    encoder_box = patches.FancyBboxPatch(
        (0.3, -0.65),
        1.6,
        1.55,
        boxstyle="round,pad=0.04",
        linewidth=1.2,
        edgecolor="#3498db",
        facecolor="#ebf5fb",
        alpha=0.35,
        linestyle="--",
        zorder=0,
    )
    ax.add_patch(encoder_box)
    ax.text(
        1.1,
        -0.72,
        "Encoder: $f_{\\theta}(z_{PCA})$\n[LeakyReLU(0.2)]",
        ha="center",
        fontsize=9.5,
        fontweight="bold",
        color="#2874a6",
    )

    # Bottleneck Marker
    bottleneck_box = patches.FancyBboxPatch(
        (2.45, -0.65),
        0.5,
        1.55,
        boxstyle="round,pad=0.04",
        linewidth=1.5,
        edgecolor="#c0392b",
        facecolor="#fadbd8",
        alpha=0.35,
        linestyle="-",
        zorder=0,
    )
    ax.add_patch(bottleneck_box)
    ax.text(
        2.7,
        -0.72,
        "Latent Bottleneck\n($d=6$)",
        ha="center",
        fontsize=9.5,
        fontweight="bold",
        color="#922b21",
    )

    # Decoder Box
    decoder_box = patches.FancyBboxPatch(
        (3.5, -0.65),
        1.45,
        1.55,
        boxstyle="round,pad=0.04",
        linewidth=1.2,
        edgecolor="#27ae60",
        facecolor="#eafaf1",
        alpha=0.35,
        linestyle="--",
        zorder=0,
    )
    ax.add_patch(decoder_box)
    ax.text(
        4.2,
        -0.72,
        "Decoder: $g_{\\phi}(z)$\n[LeakyReLU(0.2) + Linear]",
        ha="center",
        fontsize=9.5,
        fontweight="bold",
        color="#196f3d",
    )

    # 4. Reconstruction Error Loss Loop Arrow
    arrow = patches.FancyArrowPatch(
        (4.75, 0.72),
        (0.55, 0.72),
        connectionstyle="arc3,rad=-0.28",
        color="#7d3c98",
        arrowstyle="-|>",
        mutation_scale=16,
        linewidth=1.8,
        linestyle=":",
        zorder=4,
    )
    ax.add_patch(arrow)
    ax.text(
        2.62,
        1.05,
        "Anomaly Score: Mean Squared Error (MSE)\n$\\mathcal{L}_{MSE}(z_{PCA}, \\hat{z}_{PCA}) = \\frac{1}{16} \\sum_{j=1}^{16} (z_{PCA, j} - \\hat{z}_{PCA, j})^2 > \\tau_{99}$",
        ha="center",
        va="center",
        fontsize=10,
        fontweight="bold",
        color="#6c3483",
        bbox=dict(
            boxstyle="round,pad=0.4",
            facecolor="#f4ecf7",
            edgecolor="#af7ac5",
            alpha=0.9,
        ),
    )

    plt.title(
        "Undercomplete, Symmetrical MLP Bottleneck Autoencoder ($16 \\to 10 \\to 6 \\to 10 \\to 16$)",
        fontsize=13,
        fontweight="bold",
        pad=25,
    )
    plt.tight_layout()
    plt.savefig(
        "autoencoder_architecture.png", bbox_inches="tight", transparent=False
    )
    plt.show()


if __name__ == "__main__":
    draw_autoencoder_architecture()