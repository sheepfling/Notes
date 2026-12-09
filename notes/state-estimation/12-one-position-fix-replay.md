# 12. One trajectory, one stream of noisy position fixes

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: estimation, process-models, reproducibility

[Series index](readme.md) · [Process-model derivations](10-three-process-models.md) ·
[Hypothetical receiver narrative](11-a-receiver-on-a-shuttle.md)

The Shuttle vignette explains why a receiver can keep delivering the same
kind of observation while the system underneath changes. Here we test
that idea on a **synthetic laboratory stage**, not a flight trajectory.
A single reference moves continuously through commanded drive, a free
spring, and a damped return, with both position and velocity carried
across each transition.

## What the estimators see

Each reading is a timestamp and a scalar position with independent
Gaussian fuzz (0.30 m standard deviation). The observer model is
$z=p+\epsilon$ with $R=0.09$ square metres. There is no synthetic velocity
reading, no raw GNSS simulation, and no truth lookup in the estimator.
Each model receives the same seed and the same stream. Dropping a fix
does not change subsequent random draws; that step runs prediction only.

CWCV and CWCA use their usual time-invariant state transitions. The
scheduled-model comparator gets the known bench schedule and actuator
command, not the state. This answers what documented dynamics buy when
the schedule is known; it does not measure mode identification. The
truth is deterministic and the scheduled model is matched by construction
in the nominal trial. In the mismatch trial, a constant unknown drive
offset changes truth, but is not given to any filter.

Choose a process intensity for each model from the same six numerical
candidates, in its own physical units, using eight separate regularly
sampled nominal trials. Freeze the choices for the 32 evaluation trials
and the mismatch run. This is a bounded tuning exercise, not an optimal
calibration claim.

## What changes when fixes are missing

Score the position prediction **before** the measurement correction.
With regular fixes, score all predictions. With gaps, score only the
missing-fix steps. The table is for the nominal stage.

| Predictor | Regular prior RMSE | Gap-only prior RMSE | Gap errors within reported ±2σ |
| --- | ---: | ---: | ---: |
| CWCV | 0.409 m | 4.623 m | 74.2% |
| CWCA | 0.427 m | 2.952 m | 98.9% |
| Scheduled bench | 0.148 m | 0.102 m | 100.0% |

These are different samples of the run, so do not interpret the smaller
scheduled-model gap RMSE as evidence that deleting observations helps.
Likewise, CWCA covering nearly every gap error does not mean its
prediction is close: compare the uncertainty width as well as the
coverage. With an unknown drive offset of 0.25 m/s², the scheduled
model’s gap RMSE rises to 0.163 m and coverage drops to 95.5%. These
fractions are conditional on this bench and its finite set of seeds,
not proof of statistical calibration or operational GNSS accuracy.

[One seeded error trace](figures/bench-replay-error.svg) ·
[The corresponding uncertainty widths](figures/bench-replay-uncertainty.svg)

~~~shell
python3 examples/state-estimation/position_fix_replay.py --out /tmp/bench-replay
python3 examples/state-estimation/position_fix_replay.py --out /tmp/bench-mismatch --drive-offset 0.25
python3 -m pytest -q tests/state-estimation
~~~

Next exercise: move the missing-fix windows relative to the phase changes.
Keep the input stream, initial estimate, and tuning seeds fixed across
methods. Separate a good average score from an overconfident transition.
