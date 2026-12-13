"""Generate the Recamán smallest-missing-integer staircase (Python 3.10+)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def scan(steps: int) -> tuple[list[tuple[int, int]], int]:
    """Return (step, smallest missing) change points and number of distinct values."""
    if steps < 0:
        raise ValueError("steps must be nonnegative")
    seen = {0}
    x, missing = 0, 1
    changes = [(0, missing)]
    for n in range(1, steps + 1):
        back = x - n
        x = back if back >= 0 and back not in seen else x + n
        seen.add(x)
        if x == missing:
            while missing in seen:
                missing += 1
            changes.append((n, missing))
    return changes, len(seen)


def main() -> None:
    steps = 1_000_000
    changes, distinct = scan(steps)
    assert scan(0) == ([(0, 1)], 1)
    assert scan(6) == ([(0, 1), (1, 2), (4, 4)], 7)
    assert distinct == 736_749 and changes[-1][1] == 1355
    i = next(i for i, (_, y) in enumerate(changes) if y == 19)
    start = changes[i][0]
    stop, after = changes[i+1]
    assert stop == 99_734

    # n=0 is omitted on the log axis. The first visible point is n=1.
    points = changes[1:] + [(steps, changes[-1][1])]
    fig, ax = plt.subplots(figsize=(8.0, 4.65), layout="constrained")
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#f8fafc")
    ax.step(*zip(*points), where="post", color="#183470", linewidth=2)
    ax.hlines(19, start, stop, colors="#b4490b", linewidth=3,
              label="Smallest missing integer is 19")
    ax.scatter([steps], [1355], color="#183470", zorder=4)
    ax.set(xscale="log", yscale="log", xlim=(1, 1.25e6), ylim=(1.6, 2400),
           xlabel="Step n (log scale)", ylabel="Smallest unvisited integer (log scale)",
           title="Recamán’s sequence: smallest unvisited integer")
    ax.set_xticks([1, 10, 100, 1000, 10_000, 100_000, 1_000_000],
                 ["1", "10", "100", "1k", "10k", "100k", "1M"])
    ax.set_yticks([2, 4, 10, 19, 50, 100, 300, 1000],
                 ["2", "4", "10", "19", "50", "100", "300", "1,000"])
    ax.annotate("1,355 at 1M steps", (steps, 1355), xytext=(-8, 8),
                textcoords="offset points", ha="right", color="#183470")
    ax.grid(which="major", color="#dce4ef")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper left", frameon=False)
    out = Path(__file__).resolve().parent
    plt.rcParams["svg.hashsalt"] = "recaman-smallest-missing"
    svg = out / "recaman-staircase.svg"
    fig.savefig(svg, metadata={"Date": None})
    svg.write_text("".join(line.rstrip() + "\n" for line in svg.read_text(encoding="utf-8").splitlines()), encoding="utf-8")
    fig.savefig(out / "recaman-staircase.png", dpi=180)
    print(f"steps={steps:,}; distinct={distinct:,}; changes={len(changes)-1}; smallest missing={changes[-1][1]:,}")
    print(f"plateau at 19: [{start:,}, {stop:,}); jumps to {after:,}")


if __name__ == "__main__":
    main()
