# 19. Scalar and vector gains: held-out prediction

> Type: reference
> Status: needs-review
> Updated: 2026-12-10
> Tags: state-estimation, observability, verification

[Series index](readme.md) · [What persists?](15-what-persists.md) ·
[Mercury engineering study](mercury-engineering.md)

This experiment tests whether extra force coefficients improve prediction,
and separately whether the reported uncertainty reflects the errors.
The example is a three-axis laboratory motion table with calibrated command
inputs. **Its gains are analogues of scalar versus vector coefficients, not
implementations or validation of CSAC or CVAC aerodynamics.**

## Setup

Feed all estimators the same command history and noisy 3D position readings.
Assimilate fixes for 30 seconds. For the next 15 seconds all models predict
open-loop with the same known commands. The held-out clean positions are used
only for scoring. No innovations exist in that window because no fixes are
assimilated there.

Compare a fixed unit gain, one shared gain, and one gain per axis. Each model
gets the same nominal spring and damper, identical measurement covariance,
and the same white acceleration process-noise intensity. The gains are
constant within a trial; the estimated gains have prior uncertainty but no
random-walk injection. All three start at the same nominal gain of one.
The vector gain starts with independent axis uncertainty; the scalar gain
starts with the same marginal variance, but a single shared uncertainty.

The three cases isolate two different questions:

| Case | True gain structure | Which axes are driven before the holdout? |
| --- | --- | --- |
| Shared / rich | One common gain | X, Y, Z |
| Split / rich | Different axis gains | X, Y, Z |
| Split / X only | Same split gains as the rich case | X only; Y and Z appear in the holdout |

The training position response has rank 3 under rich drive and rank 1 under
X-only drive, with the initial condition fixed for this rank calculation.
That is a check on whether the experiment can reveal the gains; it is not a
claim that a rank test alone guarantees a reliable estimate with noise.
Across trials we vary the common offset of the true gains and the readout
noise, using paired draws for all models in a case.

## Process and measurement models

Per-axis model: $\dot p=v$ and $\dot v=-kp-dv+u\,g$. The commanded input
$u$ is known to the model; $g$ is the scalar gain or the corresponding
axis gain. With the gain in the state, this is a linear time-varying
system because the command is held constant on each sample interval.
The gain column in the acceleration block is $u$ for the scalar case
and $\operatorname{diag}(u)$ for the vector case. If an axis has zero command
over all training samples, its vector gain contributes a zero column to the
stacked position sensitivities.

For an interval $h$, the transition is $F=e^{Ah}$. Inject white acceleration
through $L$, not directly into the position or gain states, and integrate

$$
Q = \int_0^h e^{At} L q L^\top e^{A^\top t}\,dt.
$$

The code obtains both matrices with a block exponential and generates
reference motion independently using the closed-form held-command response.
The gain does not diffuse, but uncertainty about its value still enters
the predicted position covariance through $F P F^\top$. This is the
distinction that matters in the X-only case: an unlearned Y gain can make
a later Y prediction uncertain even though the gain is modeled as constant.

## Results

64 paired trials per case at each of three position noise levels. At
**0.06 m** per coordinate, holdout position RMSE was:

| Case | Fixed (m) | Scalar (m) | Vector (m) | Vector minus scalar, paired 95% interval (m) |
| --- | ---: | ---: | ---: | ---: |
| Shared / rich | 0.2203 | 0.0049 | 0.0091 | 0.0034 to 0.0051 |
| Split / rich | 0.4387 | 0.3834 | 0.0091 | −0.3751 to −0.3734 |
| Split / X only | 0.3903 | 0.3461 | 0.3730 | 0.0233 to 0.0306 |

Intervals resample complete paired trials and take the difference between
pooled holdout RMSEs. They describe this bench’s variability, not uncertainty
over arbitrary model families. The pattern held at **0.03 m** and **0.15 m**
readout noise as well.

In the X-only case, both fitted models had **training NIS per dimension of
0.98**. Once Y and Z were commanded, the scalar lane reported little
uncertainty about their gains even though it had only learned X. Its
holdout position NEES per dimension was about **1,841**. The vector lane
did not predict the held-out positions more accurately, but it kept the
original 0.35 standard deviation on each unexcited gain, and its holdout
position NEES was **1.12**. Neither comparison is a statement that any lane
is fully calibrated. In the matched rich cases some NEES means were below
one because the fixture has no time-varying acceleration disturbances while
the filters allow for them.

![Held-out prior error when every axis has the same gain](figures/shared-rich-holdout.svg)

![Held-out prior error when gains differ and all axes were driven](figures/split-rich-holdout.svg)

![Held-out prior error when only X was driven during training](figures/split-x-only-holdout.svg)

The plot scales vary with the case; use the table for absolute comparisons.

## Reproduce

Run from the repository root with NumPy, SciPy, and pytest installed:

    python3 examples/state-estimation/actuator_gains.py --out /tmp/gain-study
    python3 -m pytest -q tests/state-estimation/test_actuator_gains.py

Use the noise option to vary the readout standard deviation without changing
the hidden-gain draws. The output includes trial rows, epochs, summaries,
and the paired intervals.
