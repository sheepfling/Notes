"""Regenerate the figure and check its analytic reference curves."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
N, TRIALS, SHOW = 4096, 384, 192
PHI = np.exp(-1 / 12)


def main() -> None:
    rng = np.random.default_rng(20261212)
    # Pair the models by feeding them the same innovations within each trial.
    white = rng.standard_normal((TRIALS, N))
    walk = np.cumsum(white, axis=1)
    gm = np.empty_like(white)
    stationary_var = 1 / (1 - PHI**2)
    gm[:, 0] = rng.normal(scale=np.sqrt(stationary_var), size=TRIALS)
    for k in range(1, N):
        gm[:, k] = PHI * gm[:, k - 1] + white[:, k]

    f = np.fft.rfftfreq(N)[1:]
    omega = 2 * np.pi * f
    diff_sq = 4 * np.sin(omega / 2)**2
    expected_walk = 2 / diff_sq
    ar_psd = 1 / ((1 - PHI)**2 + PHI * diff_sq)
    half_power = np.arcsin((1 - PHI) / (2 * np.sqrt(PHI))) / np.pi

    # Independently check the walk result using its finite-record covariance.
    for n in (8, 15, 32):
        k = np.arange(n)
        covariance = np.minimum.outer(k + 1, k + 1)
        for j in range(1, n // 2 + 1):
            w = 2 * np.pi * j / n
            dft = np.exp(-1j * w * k)
            direct = (dft @ covariance @ dft.conj()).real / n
            np.testing.assert_allclose(direct, 2 / (4 * np.sin(w / 2)**2))
    np.testing.assert_allclose(np.diff(walk, axis=1), white[:, 1:], atol=1e-12)
    np.testing.assert_allclose(gm[:, 1:] - PHI * gm[:, :-1], white[:, 1:], atol=1e-12)
    grid = np.arange(N) / N
    np.testing.assert_allclose(
        np.mean(1 / ((1 - PHI)**2 + 4 * PHI * np.sin(np.pi * grid)**2)),
        stationary_var,
    )
    np.testing.assert_allclose(
        (1 - PHI)**2 + 4 * PHI * np.sin(np.pi * half_power)**2,
        2 * (1 - PHI)**2,
    )

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "svg.fonttype": "none",
        "svg.hashsalt": "random-process-spectra-v1", "axes.spines.top": False,
        "axes.spines.right": False, "text.color": "#1b2638",
    })
    fig, axes = plt.subplots(3, 2, figsize=(10, 8.4), sharex="col", sharey="col")
    fig.patch.set_facecolor("#f7f8fb")
    fig.suptitle("Three noises, three kinds of memory", x=.08, ha="left",
                 y=.975, fontsize=23, fontweight="bold")
    fig.text(.08, .926, "Same innovation variance. Different rules for what persists.",
             color="#48566d", fontsize=12)
    examples = [
        ("White noise", "#a84226", white, np.ones_like(f), "Stationary PSD"),
        ("Random walk", "#a53771", walk, expected_walk, "Finite-record expectation"),
        ("First-order Gauss–Markov", "#00786e", gm, ar_psd, "Stationary PSD"),
    ]
    for row, (name, color, sample, theory, label) in enumerate(examples):
        time_ax, freq_ax = axes[row]
        time_ax.set_title(name, loc="left", color=color, fontweight="bold", fontsize=12)
        time_ax.axhline(0, color="#b5bfcc", lw=.8)
        time_ax.plot(np.arange(SHOW), sample[0, :SHOW], color=color, lw=1.25)
        estimates = np.mean(np.abs(np.fft.rfft(sample, axis=1))**2, axis=0)[1:] / N
        # Dots are selected bins from the ensemble average, not smoothed data.
        sel = np.unique(np.geomspace(1, len(f), 78).astype(int) - 1)
        freq_ax.loglog(f, theory, color=color, lw=2)
        freq_ax.scatter(f[sel], estimates[sel], s=9, facecolor="white",
                        edgecolor=color, linewidth=.8, zorder=3)
        freq_ax.text(.04, .80 if row == 0 else .09, label, transform=freq_ax.transAxes, color=color,
                     fontsize=9, fontweight="bold")
        for ax in (time_ax, freq_ax):
            ax.grid(True, alpha=.24)
            ax.set_axisbelow(True)
        time_ax.set_ylabel("Value")
        freq_ax.set_ylabel("Power density")
        if row == 2:
            freq_ax.axvline(half_power, color="#526277", lw=1, ls="--")
            freq_ax.annotate("Half-power corner", (half_power, ar_psd[0] / 2),
                             xytext=(9, 7), textcoords="offset points", fontsize=8,
                             color="#38465b")
    axes[0, 0].set_ylim(-26, 26)
    axes[0, 1].set_ylim(.15, 3e6)
    axes[0, 1].set_yticks([1, 100, 10000, 1000000])
    axes[-1, 0].set_xlabel("Time (sample index)")
    axes[-1, 1].set_xlabel("Frequency (cycles per sample)")
    fig.text(.08, .028, "Left: one paired draw (first 192 samples).  Right: curves from the math; dots average 384 full records.",
             fontsize=9, color="#48566d")
    fig.subplots_adjust(left=.08, right=.977, top=.866, bottom=.095, hspace=.39, wspace=.23)
    svg = HERE / "three-noises.svg"
    fig.savefig(svg, metadata={"Date": None})
    # Matplotlib emits trailing spaces in SVG path data; keep the asset diff-clean.
    lines = svg.read_text(encoding="utf-8").splitlines()
    svg.write_text("\n".join(line.rstrip() for line in lines) + "\n",
                   encoding="utf-8", newline="\n")
    fig.savefig(HERE / "three-noises.png", dpi=155)
    print(f"27 finite-walk covariance checks passed; corner = {half_power:.6f} cycles/sample")


if __name__ == "__main__":
    main()
