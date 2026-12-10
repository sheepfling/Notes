# 18. Friendship 7: when a good innovation score hides a bad prediction

> Type: reference
> Status: needs-review
> Updated: 2026-12-10
> Tags: state-estimation, consistency, reproducibility

[Series index](readme.md) ·
[The Mercury story and coastal orbit](17-mercury-coast.md) ·
[Four questions of consistency](14-four-questions-of-consistency.md)

Inside the fictional capsule, a position reading has just arrived after a long
silence. Two questions sound almost the same: *Does this fix look surprising?*
and *Was the capsule where the filter said it was?* They are not the same,
especially if the model assigned a wide uncertainty band or if there was no
reading when the prediction was furthest off.

## One story, two numerical exhibits

- **At launch, introduce the mode change.** Follow the historical story, then
  use a separate lab heater to show when a model expects a known input to
  cease. Vary the heating contribution, the assumed switch time, and whether
  a reading arrives at the transition. That experiment has no propulsion,
  aerodynamic, or flight parameters.
- **In orbit, compare assumptions under shared evidence.** CWCV, CWCA, and
  gravity-only each predict the same synthetic 3D orbital positions. Vary
  orbit shape, readout noise, or outage timing. The models run uninterrupted
  across all three laps; the interface can display a single lap without
  restarting anything.
- **On return, end at splashdown.** The narrative continues, but the orbital
  model stops being the right model. We do not claim measured or simulated
  filter performance on powered ascent, atmospheric return, or splashdown.

The optional HTML companion has the full story as a schematic and both
experiments below it. The 27 coast presets select already-computed outcomes.
The heater controls recalculate their results in the browser. The globe
is decorative, not the truth trace used by either experiment.

## Two scores with different denominators

For a three-component position fix, the innovation is observed minus
predicted position. NIS divides this residual’s energy by its predicted
innovation covariance $S=P^-_{rr}+R$. Position NEES instead compares
predicted position with clean reference position using just the marginal
prior covariance $P^-_{rr}$. Divide both statistics by three so that one is
the idealized reference value per observed dimension, not a pass/fail rule.
These are **position-marginal NEES** results, not full-state NEES: we do not
reward or penalize models for having different latent acceleration states.

![Position error across the three laps](figures/orbital-coast-error.svg)

Report a mean for each whole trial, then average those means. Each of 27
settings (three orbit shapes, three sensor-noise scales, three fix schedules)
has 64 independent readout-noise trials. All schedules use the same underlying
noise draws for a given seed, with a separate mask. Uncertainty of the
reported means is shown with percentile intervals from 2,000 bootstrap
resamples of whole trials. These are conditional on the synthetic path and
fixed tuning, not χ² acceptance bands or evidence of whiteness. The same
seed labels recur across conditions for paired comparisons; do not pool
conditions as though they were independent. Noise parameters were calibrated
on distinct seeds as described in [Chapter 17](17-mercury-coast.md).

At eccentricity 0.04, with 1 km standard deviation and the base outage
schedule, there are 270 predictions and 237 retained fixes per run:

| Model | Prior position RMSE (km) | Mean NIS / 3 | Position NEES / 3 | Gap-only position NEES / 3 |
| --- | ---: | ---: | ---: | ---: |
| CWCV | 1126.25 | 0.00138 | 0.00231 | 0.00900 |
| CWCA | 590.63 | 1.10 | 1.40 | 3.52 |
| Gravity only | 1.27 | 0.986 | 1.02 | 1.11 |

CWCA's gap-only interval of **3.41 to 3.63** is nowhere near its NIS
interval of **1.09 to 1.11**. They describe different quantities on
different portions of the clock. The CWCV lane shows another failure of
intuition: very small normalized scores can accompany enormous errors when
the predicted covariance is excessively broad. The gravity-only lane has
a structural advantage because gravity is how this synthetic reference moves.
It does not test the scalar or vector aerodynamic models.

## The local view of a switch

At the default heater setting and with no gap, the two predictions receive
the same 11 observations in the scoring window. Mean NIS in that window went
from **0.81** for the on-time assumption to **21.44** when the model expected
heating to last four samples longer. Look at the signs and timing of the
individual innovations before squaring them. Turning on the gap leaves
only five readings in that window; it changes the denominator, not what
actually happened to the temperature.

## Reproduce

Run from the repository root with Python and NumPy installed:

    python3 examples/state-estimation/mercury_monte_carlo.py --out /tmp/mercury
    python3 -m pytest -q tests/state-estimation/test_mercury_monte_carlo.py

To generate the offline HTML with the same data, pass the template
**examples/state-estimation/friendship-7.template.html** with **--template**.
The output also includes the individual trial CSV and the summarized JSON.
