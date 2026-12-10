# 17. Friendship 7: what the next fix can tell us

> Type: reference
> Status: needs-review
> Updated: 2026-12-10
> Tags: state-estimation, orbital-coast, reproducibility

[Series index](readme.md) · [Process noise](09-derive-the-noise.md) ·
[One clock, three regimes](16-one-clock-three-regimes.md)

The story begins and ends inside the capsule. On the pad there is a position,
but no position reading can say how acceleration will change next. In orbit,
the horizon keeps turning even when the receiver goes quiet. On the way back,
the same repeating-motion assumption no longer describes the view out the
window. End at splashdown, not with a graph purporting to score the return.

[Friendship 7](https://www.nasa.gov/mission/mercury-atlas-6-friendship-7/) is
the narrative anchor: three orbits and an Atlantic splashdown. The optional
HTML companion draws that story schematically. The Python study below is a
different artifact, using an already-orbiting fictional satellite. No
Mercury coordinates, telemetry, or real onboard GPS are used. NASA’s
[own historical orbit exercise](https://ntrs.nasa.gov/citations/20160000809)
is a useful separate reading, not the source of our synthetic truth.

## One question per lap

1. **Orbit 1: What persists?** Give all three models the same position fixes.
   Compare what they predict before the next reading. CWCV extends a straight
   line, CWCA extends the acceleration it has inferred, and the gravity-only
   lane continually bends the prediction toward the center.
2. **Orbit 2: What happens in silence?** Hide a block of readings without
   changing the sample clock or the underlying noise draws. Keep the last
   state and covariance moving forward. Watch physical position error, not a
   substitute for an innovation that never happened.
3. **Orbit 3: What does the next reading tell us?** Compare the physical
   error with the innovation in units of predicted uncertainty. A convincing
   aggregate innovation score does not tell you how far a prediction wandered
   while nobody was measuring it.

Use launch and return as changes in assumptions in the narrative, not as
scored filter legs. A writing variant can change the opening’s place or the
order in which the reader learns what the instruments report. The numerical
controls here affect only an existing coast: orbit shape, readout noise, and
the timing of missing fixes. No launch-site, booster, ascent, or entry
dynamics are inferred from those settings.

## Separate the mean model from the uncertainty

In normalized coordinates with unit gravitational parameter, let the position
and velocity be $r$ and $v$. The drift is $\dot r=v$ and
$\dot v=g(r)=-r/\lVert r\rVert^3$. Perturbing position changes acceleration
by $Dg(r)\,\delta r$, where

$$
Dg(r)=\frac{3rr^\top}{\lVert r\rVert^5}-\frac{I}{\lVert r\rVert^3}.
$$

This is the lower-left block of the local drift derivative $A$; the
upper-right block is $I$. If an acceleration disturbance has white intensity
$q$ per axis, it enters with $L=[0;I]$. Over a prediction step the code
integrates the mean and

$$
\dot P=A P+P A^\top+qLL^\top
$$

together. The positive-intensity option increases uncertainty; it is not drag
and does not remove orbital energy from the mean. Along the predicted mean,
the same equation propagates the previous uncertainty and accumulates new
uncertainty. That differs from adding a fixed diagonal matrix at every
reading. CWCV and CWCA instead use their exact integrated white-acceleration
and white-jerk covariances from [Chapter 7](07-wiener-motion-models.md).

All three use the same position-only observation update; the gravity lane
has nonlinear prediction linearized about the mean. Initialization uses
two noisy fixes for position and a velocity difference, not truth. Position
and velocity start with the corresponding positive cross-covariance; the
velocity prior also covers the finite-difference approximation. The
reference is an analytic tilted ellipse, not a copy of the filter’s
numerical integration. It has no unmodeled forces.

## What happened when the fixes went away

Each run has 270 predicted positions over about **4 hours 52 minutes** and
three synthetic laps. Sixteen seeds vary the observation noise; they do not
represent sixteen different spacecraft. The two default outages mask 33
readings per trial. At about 65 seconds per sample these are deliberately
long gaps. All lanes are continuous, with no resets between laps.

The table reports **gap-only prior position RMSE** in km. Vary one thing
from the first row at a time; do not mistake a noisier trace for different
dynamics.

| Case | CWCV | CWCA | Gravity only |
| --- | ---: | ---: | ---: |
| Eccentricity 0.040; 1 km readout standard deviation | 2856.53 | 1433.40 | 0.388 |
| Near-circular, eccentricity 0.005 | 2691.56 | 1280.48 | 0.383 |
| Same outages moved 30 samples later | 2630.40 | 1244.56 | 0.331 |
| Readout standard deviation increased to 3 km | 2856.36 | 1596.88 | 1.164 |

The large gravity-only advantage is a matched-model demonstration. Most
revealing here is **CWCA**: in the first row, mean NIS per dimension was
**1.09** on observed fixes, but its gap-only error was about **1,433 km**.
That is departure from the synthetic reference, not numerical blow-up:
the predictions remain finite. The loss of position accuracy during the
long outages is real in the fixture even though the observed innovations
look ordinary in aggregate. Neither statistic by itself tests whiteness.

![Orbital coast prior error on a log scale](figures/orbital-coast-error.svg)

![Orbital innovations plotted only at retained fixes](figures/orbital-innovations.svg)

The intensities were selected separately on four disjoint seeds with regular
fixes and frozen across the evaluation cases. The gravity lane chose zero
new process noise on this deterministic fixture. CWCV reached the upper
end of the finite tuning grid; do not read its score as a best attainable
CWCV result. No result is a claim about an actual spacecraft or about
aerodynamic coefficient estimation. For the latter, the follow-on still has
to show whether added coefficients are observable when forces change
direction and whether they improve held-out predictions.

## Reproduce

Use Python with NumPy; run the example from the repository root:

```shell
python3 examples/state-estimation/orbital_coast.py --out /tmp/coast
python3 examples/state-estimation/orbital_coast.py --eccentricity .005 --out /tmp/coast-circular
python3 examples/state-estimation/orbital_coast.py --gap-shift 30 --out /tmp/coast-shifted
python3 examples/state-estimation/orbital_coast.py --noise-km 3 --out /tmp/coast-noisier
python3 -m pytest -q tests/state-estimation/test_orbital_coast.py
```

Read the trace CSV for each sample. It includes missing-fix flags, prior
position errors, and a blank innovation field where appropriate. Use the
summary CSV to compare cases without relying on the plotted seed.
