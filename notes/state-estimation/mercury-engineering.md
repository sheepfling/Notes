# Friendship 7: engineering study guide

> Type: reference
> Status: needs-review
> Updated: 2026-12-10
> Tags: state-estimation, orbital-coast, reproducibility

[Series index](readme.md) · [Gravity-only coast](17-mercury-coast.md) ·
[Trial-level consistency](18-mercury-consistency.md)

## Coverage

| Phase | Represented by | Scored |
| --- | --- | --- |
| Launch and insertion | Phase schematic and historical context | No |
| Orbital coast | Three consecutive laps of a synthetic 3D satellite | Yes |
| Return and recovery | Phase schematic through Atlantic splashdown | No |

This is not a flight reconstruction. The historical framing comes from
[NASA’s Friendship 7 mission record](https://www.nasa.gov/mission/mercury-atlas-6-friendship-7/).
The adjustable heater-mode experiment is independent of the flight story.
The [scalar/vector gain bench](19-scalar-and-vector-gains.md) is also separate.
It does not exercise CSAC or CVAC aerodynamics on the Mercury scenario.

## Grid and variation

- Orbit shapes: eccentricity 0.005, 0.040, 0.065, all with the same scale.
- Readout-noise standard deviation: 0.3, 1.0, 3.0 km per coordinate.
- Fix schedules: regular, two outages, the same outages 30 samples later.
- All 27 combinations. Each has 64 independent noise trials. Within a
  trial, reuse the draws across settings and between all three model lanes.
- Do not count time samples as independent Monte Carlo runs. Intervals in
  the score cards resample trial-level means. They are conditional on the
  synthetic path within each setting, not across the entire scenario grid.

## Reading the plots

1. **Position RMSE** is computed across trials from the squared 3D prior
   position error. The export also includes the 90th percentile of the
   position-error radius.
2. **Reported RMS spread** is the square root of the mean trace of the
   prior 3D position covariance. It uses the same vertical scale as position
   RMSE. Covariance is not a measurement and need not agree with actual error.
3. **NIS per dimension** is shown only on timestamps with a fix. The line
   stops through each outage; it does not drop to zero.
4. **Position NEES per dimension** uses the 3D prior position covariance
   and synthetic truth, so it is defined during outages. It shares an axis
   scale with NIS, although it uses a different residual and covariance.

Time is elapsed coast minutes. Vertical axes are logarithmic. Changing the
plot window does not rerun or reset the estimator; it crops the same clock.
Switching scenario settings may rescale the vertical axes. Shaded intervals
indicate missing fixes; dashed vertical lines separate laps. Data are
available in **coast-epochs.csv** and **coast-trials.csv**.

## Reproduce

From the repository root, use Python 3.12 or later:

```shell
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy scipy pytest
python3 -m pytest -q tests/state-estimation
```

Generate the HTML and CSVs from the versioned template:

```shell
python3 examples/state-estimation/mercury_monte_carlo.py --out /tmp/mercury \
  --template examples/state-estimation/friendship-7.template.html
```

Open the resulting **/tmp/mercury/Friendship-7.html** in a browser. The
template itself is not the runnable viewer. Open the viewer with
**?selftest=1** on its file URL to exercise the page controls; success sets
the HTML body's **data-selftest** attribute to **passed**.
