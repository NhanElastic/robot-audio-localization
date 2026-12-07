
import matplotlib.pyplot as plt
import numpy as np


def plot_doa_2d(mic_positions, results):
    """
    Visualize microphone array and 2D DOA estimation.

    Args:
        mic_positions: ndarray, shape (3, n_mics), meters.
        results: list of tuples (true_azimuth_deg, estimated_azimuth_deg).
    """
    fig, ax = plt.subplots(figsize=(9, 9))

    # Microphone positions
    ax.scatter(
        mic_positions[0],
        mic_positions[1],
        color="blue",
        s=80,
        label="Microphones",
        zorder=3,
    )

    for i in range(mic_positions.shape[1]):
        ax.annotate(
            f"M{i}",
            (mic_positions[0, i], mic_positions[1, i]),
            xytext=(7, 7),
            textcoords="offset points",
        )

    # Array center
    ax.scatter(
        0, 0,
        color="black",
        marker="x",
        s=100,
        label="Array center",
        zorder=4,
    )

    colors = ["tab:green", "tab:orange", "tab:purple", "tab:brown"]

    for i, result in enumerate(results):
        true_az, est_az = result
        color = colors[i % len(colors)]

        true_rad = np.deg2rad(true_az)
        est_rad = np.deg2rad(est_az)

        true_vec = np.array([np.cos(true_rad), np.sin(true_rad)])
        est_vec = np.array([np.cos(est_rad), np.sin(est_rad)])

        # Ground truth direction
        ax.quiver(
            0, 0,
            true_vec[0], true_vec[1],
            angles="xy",
            scale_units="xy",
            scale=1,
            color=color,
            width=0.006,
            label=f"True {i + 1}: {true_az:.1f}°",
        )

        # Estimated direction
        ax.plot(
            [0, est_vec[0]],
            [0, est_vec[1]],
            linestyle="--",
            color=color,
            linewidth=2,
            label=f"Estimated {i + 1}: {est_az:.1f}°",
        )

    limit = max(
        1.2,
        np.max(np.abs(mic_positions[:2])) * 1.5,
    )

    ax.set_xlim(-limit, limit)
    ax.set_ylim(-limit, limit)

    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    ax.set_title("2D Direction of Arrival Estimation")

    ax.set_aspect("equal")
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.legend(fontsize=8)
    plt.tight_layout()
    plt.show()


def plot_doa_3d(mic_positions, results):
    """Visualize 3D DOA estimation."""

    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection="3d")

    ax.scatter(
        *mic_positions,
        color="blue",
        s=60,
        label="Microphones",
    )

    for i in range(mic_positions.shape[1]):
        ax.text(*mic_positions[:, i], f" M{i}", fontsize=8)

    ax.scatter(
        0, 0, 0,
        color="black",
        marker="x",
        s=80,
        label="Array center",
    )

    colors = ["tab:green", "tab:orange", "tab:purple", "tab:brown"]

    for i, result in enumerate(results):
        true_az, true_el, est_az, est_el = result
        color = colors[i % len(colors)]

        def direction(az, el):
            return np.array([
                np.cos(el) * np.cos(az),
                np.cos(el) * np.sin(az),
                np.sin(el),
            ])

        true_vec = direction(true_az, true_el)
        est_vec = direction(est_az, est_el)

        ax.quiver(
            0, 0, 0,
            *true_vec,
            color=color,
            length=1.0,
            normalize=True,
            arrow_length_ratio=0.12,
            label=f"True {i + 1}",
        )

        ax.plot(
            [0, est_vec[0]],
            [0, est_vec[1]],
            [0, est_vec[2]],
            linestyle="--",
            color=color,
            label=f"Estimated {i + 1}",
        )

    limit = 1.1
    ax.set_xlim(-limit, limit)
    ax.set_ylim(-limit, limit)
    ax.set_zlim(-limit, limit)

    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    ax.set_zlabel("Z (m)")
    ax.set_title("3D DOA Estimation")
    ax.set_box_aspect((1, 1, 1))
    ax.legend(fontsize=8)

    plt.tight_layout()
    plt.show()
