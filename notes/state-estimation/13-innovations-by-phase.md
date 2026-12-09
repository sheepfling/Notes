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

## A joined display is not a continuous run

The Shuttle vignette motivates two analysis protocols. For historical
segments from different sources, start each segment separately and do
not score a made-up transition. In a controlled continuous experiment,
score through changes in the process model, carrying the previous state
and covariance forward. The experiment below exercises both protocols on
the **same synthetic bench**. It does not score STS-118.

The continuous protocol carries state through the phase boundaries. The
independent protocol initializes each window from its first available
position fix, with position variance `R`, zero initial velocity and
acceleration, and unit variance for the unobserved components. A missing
fix cannot initialize a window, and the initializing fix is not scored in
either protocol. Both runs use the same observations, phase clocks,
process noise values, and scored rows. Tuning is frozen from the regular
continuous run, not re-optimized separately for each protocol.

| Gapped bench phase | Scheduled model carry RMSE | Scheduled model reset RMSE |
| --- | ---: | ---: |
| Driven stage | 0.22 m | 0.22 m |
| Free spring | 0.09 m | 0.42 m |
| Damped return | 0.12 m | 0.93 m |

Each row uses 768 prior predictions over 32 trials. This example starts
both later phases with useful carried state in the correctly specified
scheduled model. Carrying state is not always better: CWCV spring RMSE
was 4.64 m carried versus 3.99 m reset in these trials. Use the CSV to
compare phase-specific innovation counts and NIS on the same fixes, not
to declare a universal winner.

[Gapped bench: driven stage](figures/bench-replay-protocol-1.svg) ·
[free spring](figures/bench-replay-protocol-2.svg) ·
[damped return](figures/bench-replay-protocol-3.svg).
The three panels use phase-specific vertical scales.

~~~shell
python3 examples/state-estimation/replay_protocols.py --out /tmp/replay-protocols
~~~

The command writes three SVGs and `phase-protocols.csv`. The historical
playlist would use the independent-window rules once a source provides
usable positions and timestamps; the current historical exhibit is a
mission chronology and source inventory, not a positional replay.
