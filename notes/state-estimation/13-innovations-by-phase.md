# 13. What the innovations say in each phase

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: estimation, process-models, visualization

[Series index](readme.md) · [Shared position-fix replay](12-one-position-fix-replay.md) ·
[Shuttle vignette](11-a-receiver-on-a-shuttle.md)

Show the trajectory and the measurement question separately. The
Shuttle vignette traces the mission phases conceptually. The quantitative
panels below are the three phases of the **synthetic bench**, not
flight telemetry, a Shuttle flight model, or a real GNSS replay.

## Read the three panels together

1. **Signed prior error:** predicted position minus truth. Defined even
   when the observation was dropped, because the bench has known truth.
2. **Innovation:** observed position minus predicted position, before
   updating the filter. It includes readout noise. There is no innovation
   where no fix arrived; dots are not connected across the gray windows.
3. **Standardized innovation:** divide by the prediction's measurement
   standard deviation, $\sqrt{P^-_{pp}+R}$. The dashed reference lines at
   ±2 are visual guides, not a statistical acceptance test.

[Regular fixes: all three phases](figures/bench-innovation-regular.svg) ·
[Missing fixes: all three phases](figures/bench-innovation-gaps.svg)

Both figures use the same vertical scale for corresponding panels. The
phase strips are driven stage (0–5 s), free spring (5–10 s), and damped
return (10–15 s). The interval ending exactly at a boundary belongs to
the old phase. The dropout windows omit 12 spring and 11 return fixes.
All estimators use the same observations and frozen tuning from Part 12.

## Compare phases, not just the whole run

Each phase has 25 prediction times per trial. Across 32 seeds that is
800 predictions per phase; the dropout scenario has 800, 416, and 448
observed innovations, respectively. These counts are samples, not
independent degrees of freedom.

| Gap scenario phase | CWCV mean NIS | CWCA mean NIS | Scheduled bench mean NIS |
| --- | ---: | ---: | ---: |
| Driven stage | 0.739 | 0.789 | 0.963 |
| Free spring | 1.753 | 0.988 | 0.780 |
| Damped return | 0.883 | 0.961 | 1.051 |

For one scalar position channel, the normalized innovation squared
(NIS) is the square of the standardized innovation. A value near one
on average is not evidence that the predictions stayed close in the
gaps: there are no innovations to score in the middle of a gap. In the
free-spring window, CWCA averages about one on observed fixes but still
has a 2.51 m **phase-wide prior** RMSE in this run. Check the prior-error
panel and the readout count before interpreting the statistic.

~~~shell
python3 examples/state-estimation/innovation_dashboard.py --out /tmp/phase-replay
python3 -m pytest -q tests/state-estimation
~~~

The command writes both SVGs and a phase CSV with counts, prior RMSE,
signed mean standardized innovation, mean NIS, and the fraction outside
±2. The figures show a single seed; the CSV aggregates the configured
trials. It reports what this synthetic benchmark did, not a formal test
of whiteness, model identification, or a flight-duration claim.
