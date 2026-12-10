# Estimation lab: plots you can regenerate

> Type: how-to
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, applied-math, reproducibility

[Series index](readme.md)

Run the [annotated Python experiment](../../examples/state-estimation/estimation_lab.py)
from the repository root with Python 3.10 or later. It uses only the standard library and writes
standalone SVGs. Open them in a browser; there is no live dataset.

```shell
python3 examples/state-estimation/estimation_lab.py --out /tmp/estimation-lab
python3 examples/state-estimation/estimation_lab.py --out /tmp/estimation-variant \
  --beta 2 --noise-variance 0.25
python3 examples/state-estimation/wiener_lab.py --out /tmp/stage
python3 examples/state-estimation/dynamics_lab.py --out /tmp/dynamics-lab
python3 examples/state-estimation/noise_lab.py --out /tmp/noise-lab
python3 examples/state-estimation/process_models_lab.py --out /tmp/process-models
python3 examples/state-estimation/position_fix_replay.py --out /tmp/bench-replay
python3 examples/state-estimation/innovation_dashboard.py --out /tmp/phase-replay
python3 examples/state-estimation/continuous_bench.py --out /tmp/continuous-bench
python3 -m pytest tests/state-estimation
```

The first run should print 4.5 (exact and conditional Hermite), 2.5 (full
axis and conditional two-node), and 3.5 (frozen coefficient). The second
should print 7.25 for the exact and conditional Hermite answers. The printed
β selects one comparison; the chart always sweeps β from 0 to 3.

| Read | Plot | Exercise |
| --- | --- | --- |
| [Kalman update](01-kalman-and-covariance.md) | [Temperature and bias](figures/kalman-coupling.svg) | Increase probe noise; predict what happens to the cross-covariance. |
| [Continuous time](03-continuous-time.md) | [Accumulated process noise](figures/interval-noise.svg) | Compare the long-gap random walk with a mean-reverting offset. |
| [Multiple modes](04-mixtures-and-particles.md) | [Mixture versus matched Gaussian](figures/two-modes.svg) | Bring the mode means closer. Keep the matched variance consistent. |
| [Batch calibration](05-batch-estimation-and-tests.md) | [Gain variance versus input spacing](figures/calibration-spacing.svg) | Halve the input spread. Check how much the variance changes. |
| [Conditional integration](06-conditional-integration.md) | [Variance versus interaction strength](figures/conditional-cubature.svg) | Change β and R; identify which errors come from the rule and which from the model simplification. |

The [motion stage lab](07-wiener-motion-models.md) adds [position estimates](figures/stage-estimates.svg)
and [posterior uncertainty](figures/stage-uncertainty.svg). Change `--gap` to compare
what happens when position readings are missing.
The [dynamics lab](08-dynamics-and-noise.md) adds three experiments on drift,
known drive inputs, and time-varying diffusion.

The checks are numerical fixtures, not a comparison of production filter
libraries or performance. Variances use synthetic, internally consistent units.
