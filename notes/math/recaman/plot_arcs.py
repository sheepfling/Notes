"""Draw the first 24 Recamán jumps as geometric semicircles."""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def terms(steps: int) -> list[int]:
    seen = {0}
    values = [0]
    for n in range(1, steps + 1):
        back = values[-1] - n
        values.append(back if back >= 0 and back not in seen else values[-1] + n)
        seen.add(values[-1])
    return values


def main() -> None:
    a = terms(24)
    assert len(set(a[:24])) == 24
    assert (a[19], a[20], a[23], a[24]) == (62, 42, 18, 42)
    assert [abs(v - u) for u, v in zip(a, a[1:])] == list(range(1, 25))

    navy, orange, ink = "#234b85", "#a44716", "#182638"
    fig, ax = plt.subplots(figsize=(8.8, 4.1), layout="constrained")
    ax.set_aspect("equal")
    ax.axhline(0, color="#748298", lw=1, zorder=1)
    for n in [*range(1, 20), 21, 22, 23, 20, 24]:
        u, v = a[n-1], a[n]
        sign = 1 if v > u else -1
        mid, r = (u + v) / 2, n / 2
        theta = [i * math.pi / 100 for i in range(101)]
        xx = [mid - sign * r * math.cos(t) for t in theta]
        yy = [sign * r * math.sin(t) for t in theta]
        highlight = n in (20, 24)
        color = (navy if sign == 1 else orange) if highlight else "#9dabbd"
        ax.plot(xx, yy, color=color, lw=2.9 if highlight else 1.15,
                alpha=1 if highlight else 0.65, zorder=4 if highlight else 2)
        if highlight:
            ax.annotate("", (xx[65], yy[65]), (xx[54], yy[54]),
                        arrowprops=dict(arrowstyle="-|>", color=color, lw=1.7), zorder=5)
            ax.text(mid, sign * (r + 1.4), f"Step {n}: {u} → {v}",
                    ha="center", va="bottom" if sign == 1 else "top",
                    color=color, weight="bold", fontsize=11)
    ax.scatter(sorted(set(a)), [0] * len(set(a)), s=12, color="#8290a3", zorder=3)
    ax.scatter([42], [0], s=74, facecolor=ink, edgecolor="white", linewidth=1.2, zorder=6)
    ax.text(42, -1.2, "42", color=ink, weight="bold", ha="center", va="top",
            bbox=dict(facecolor="white", alpha=.93, edgecolor="none", pad=.7), zorder=7)
    ax.text(1, 14, "Addition", color=navy, weight="bold", fontsize=11)
    ax.text(1, -12.5, "Subtraction", color=orange, weight="bold", fontsize=11)
    ax.set(xlim=(-2, 64), ylim=(-15.5, 17), yticks=[],
           xticks=[0, 10, 20, 30, 40, 50, 60],
           xlabel="Position on the number line", title="The first 24 jumps of Recamán’s sequence")
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(axis="x", length=0, colors=ink)
    folder = Path(__file__).resolve().parent
    plt.rcParams["svg.hashsalt"] = "recaman-arcs"
    svg = folder / "recaman-arcs.svg"
    fig.savefig(svg, metadata={"Date": None})
    svg.write_text("".join(line.rstrip() + "\n" for line in svg.read_text(encoding="utf-8").splitlines()), encoding="utf-8")
    fig.savefig(folder / "recaman-arcs.png", dpi=180)


if __name__ == "__main__":
    main()
