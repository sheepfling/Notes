# 16. One clock, three regimes

> Type: reference
> Status: needs-review
> Updated: 2026-12-10
> Tags: state-estimation, process-noise, reproducibility

[Series index](readme.md) · [Shuttle vignette](11-a-receiver-on-a-shuttle.md) ·
[What persists?](15-what-persists.md)

**Can a predictor carry what it learned across a change in dynamics?** Yes,
on this 36-second test rail. With position fixes missing around both joins, the
scheduled bench model had 0.34 m prior RMSE in the final segment when it carried
its estimate forward, versus 9.86 m for one deliberately simple reset strategy.
Those numbers are from an off-nominal synthetic bench, not Shuttle data or
results for a flight navigation model.

## One reference and one sensor stream per run

The rig starts at rest, runs under a motor for 8 seconds, oscillates on a spring
for 16 seconds, then enters a velocity-damped section for 12 seconds. Position
and velocity are continuous at the boundaries. The reference uses closed-form
solutions with a small unmodeled drive ramp and spring and damping parameters
different from the scheduled predictor's. There is no trajectory from NASA in
the experiment. The [Shuttle chapter](11-a-receiver-on-a-shuttle.md) remains a
historical analogy for why the process model might change.

![Bench position from start through all three segments](figures/continuous-bench-reference.svg)

Sample every 0.2 s. Every lane sees the same nominal motor command and noisy
position fixes, with readout standard deviation 0.30 m. Missing fixes are
explicit records on the same clock: steps 35–49, 73–86, 115–130, and 150–163
are omitted in the gap condition. Step 40 is the last drive prediction and
step 120 is the last spring prediction. The first steps under the new models
are 41 and 121; both are missing a fix in the gap condition.

- **CWCV:** velocity persists apart from white acceleration disturbances.
- **CWCA:** a residual acceleration persists apart from white jerk disturbances.
  The commanded acceleration is separate from that residual.
- **Scheduled bench:** the known rig schedule supplies the drift family at each
  step. This lane knows when the spring and damper engage; it is not detecting
  the mode from data. No lane receives the actual reference parameters.

Each runs the same position-only Kalman update. In the carried replay, the
previous posterior enters every prediction. In the window control, position is
reinitialized to the most recent available reading from the previous window,
with a 5 m position standard deviation; velocity, residual acceleration, and
cross-covariances are reset. The window uses neither future fixes nor reference
truth. It can start from a stale reading, particularly at a join inside a gap.
It illustrates this specific reset policy, not the best possible independent
window initialization.

## What changes in the prediction

For elapsed interval $h$, the prior covariance is

$$
P^- = F P^+ F^\top + Q,\qquad
Q = q \int_0^h e^{A\tau}LL^\top e^{A^\top\tau}\,d\tau,
\qquad F=e^{Ah}.
$$

The common deterministic input adds to the mean, not directly to $Q$. For
CWCV, $L=(0,1)^\top$ and a unit impulse has influence $(\tau,1)^\top$.
With the spring engaged, the same acceleration noise has influence
$(\sin(\omega\tau)/\omega,\cos(\omega\tau))^\top$. With viscous damping at rate
$d$, it has influence $((1-e^{-d\tau})/d,e^{-d\tau})^\top$. Outer products of
these influences give distinct $Q$ matrices even at fixed intensity.
CWCA instead integrates jerk into position, velocity, and residual acceleration;
its impulse influence is $(\tau^2/2,\tau,1)^\top$. See the derivations in
[Chapter 7](07-wiener-motion-models.md) and [Chapter 10](10-three-process-models.md).
At each boundary, the scheduled model keeps the same $(p,v)$ state and covariance
but starts propagating them under the new $F$ and $Q$.

The intensity for each lane was selected against prior position error on eight
regular-fix trials (seeds 10000–10007) and frozen for both protocols and both
evaluation conditions. Intensity units differ: $\mathrm{m^2/s^3}$ for white
acceleration and $\mathrm{m^2/s^5}$ for white jerk. The two-state lanes coincide
in driven-segment dynamics at equal intensity, so differences in that segment
should not be credited to the scheduled spring or damper.

## What actually happened

64 held-out *readout-noise* trials (seeds 0–63) for each condition. The
reference motion is fixed, so these are not 64 independent physical runs.
For the carried replay with missing fixes:

| Segment | Prior RMSE: CWCV / CWCA / scheduled (m) | Mean NIS: CWCV / CWCA / scheduled | Predictions / innovations per trial |
| --- | --- | --- | --- |
| Drive (8 s) | 0.56 / 0.90 / 0.31 | 0.62 / 0.73 / 0.81 | 40 / 34 |
| Spring (16 s) | 11.72 / 7.33 / 1.00 | 1.92 / 0.99 / 1.16 | 80 / 51 |
| Damper (12 s) | 2.15 / 18.31 / 0.34 | 0.61 / 0.72 / 0.77 | 60 / 36 |

In the spring, CWCA's **mean NIS of 0.99** looks close to the scalar
reference of one, yet its prior RMSE at missing fixes was **10.53 m**.
NIS averages only the innovations that exist. A predictor can go badly off
course in a gap, then assign the returning observation enough variance that
its standardized residual looks ordinary. Neither mean NIS nor the coverage
fraction tests temporal whiteness or establishes calibration. See
[Chapter 14](14-four-questions-of-consistency.md) for diagnostics that separate
those claims.

![Signed prior error and innovations with carried state](figures/continuous-bench-carried.svg)

![Signed prior error and innovations with reset windows](figures/continuous-bench-windows.svg)

Read the two dashboards on the same vertical scales. Top: signed prior
error; middle: observed position minus predicted position; bottom: that
innovation divided by $\sqrt{P^-_{pp}+R}$. Gray bands are gaps; there are no
innovation dots there. The SVGs show seed 731, not an average. The CSV
summaries include both protocols with and without gaps, phase-wide and
gap-only prior RMSE, coverage, and counts. Large advantages here are
conditional on the model schedule and fixture; they do not establish a
general preference for switched models. Carrying state can also carry a
bad estimate, as the CWCV spring numbers for the two protocols illustrate.

## Reproduce

Run from the repository root (Python standard library; pytest for tests):

```shell
python3 examples/state-estimation/continuous_bench.py --out /tmp/continuous-bench
python3 -m pytest -q tests/state-estimation/test_continuous_bench.py
```

**Exercise:** Move the gap at the second join to the middle of the damping
window. Keep the noise stream and intensities fixed. Compare gap-only
position RMSE with mean NIS, then explain which rows are eligible for each
statistic and why the reset is less sensitive to a stale reading.
