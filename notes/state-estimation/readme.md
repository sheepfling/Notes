# Estimating what you can’t measure: a state estimation reading series

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, applied-math

A temperature probe reads a number. It does not tell you whether the room
actually warmed up or whether the probe drifted. This series starts there and
builds up the mathematics for separating a hidden state from noisy observations.
Each part pairs a public reference with a small calculation and a research task.

| Part | Question | Research deliverable |
| --- | --- | --- |
| [1. Kalman, covariance, and square roots](01-kalman-and-covariance.md) | What should one noisy observation change? | A hand-solvable update and covariance invariants. |
| [2. Nonlinear measurements and cubature](02-nonlinear-measurements.md) | When do linearization and numerical integration disagree? | Exact Gaussian moments beside three approximations. |
| [3. Time, drift, and process noise](03-continuous-time.md) | What uncertainty accumulates between samples? | A closed-form oracle for irregular sampling. |
| [4. Modes, mixtures, and particles](04-mixtures-and-particles.md) | When does a single mean tell the wrong story? | A tiny mixture and an exactly enumerable particle update. |
| [5. Batch estimation and trustworthy tests](05-batch-estimation-and-tests.md) | What can a batch of readings actually identify? | Full-rank and rank-deficient calibration fixtures. |

The best general reading companion is Särkkä and Svensson,
[*Bayesian Filtering and Smoothing*, 2nd ed.](https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf).
Read parts 1–2 first, then choose part 3 for time modeling, part 4 for
non-Gaussian inference, or part 5 for calibration.

## Part II: Beyond the baseline

Start with [conditional integration](06-conditional-integration.md). Use
the [estimation lab](lab.md) to regenerate the plots or change inputs.
Then compare [CWCV, CWCA, and held-noise models](07-wiener-motion-models.md)
on the same noisy lab-stage data, followed by [curved drift, known inputs,
and changing noise](08-dynamics-and-noise.md). Finish with the
[derivation from SDE to process covariance](09-derive-the-noise.md), including
state-dependent diffusion and a calibration noise floor.
Compare [three worked lab process models](10-three-process-models.md)
with the same noise injection and different deterministic drift.
The [hypothetical Shuttle receiver vignette](11-a-receiver-on-a-shuttle.md)
ties the experiments together, without treating them as flight models.
Then run the [shared position-fix replay](12-one-position-fix-replay.md)
to compare prior errors and uncertainty with regular and missing fixes.
The [phase innovation dashboard](13-innovations-by-phase.md) separates
truth-based prior error from actual measurement innovations. The
[statistical consistency lab](14-four-questions-of-consistency.md) adds
clock-aware lag one, prior coverage, and independent-trial intervals.
[What persists?](15-what-persists.md) compares holding acceleration with
holding a physical coefficient and derives the resulting process covariance.
It is the worked follow-on to the [Shuttle launch-to-landing study](11-a-receiver-on-a-shuttle.md#follow-on-what-persists-from-launch-to-landing).
[One clock, three regimes](16-one-clock-three-regimes.md) runs the extended
bench with shared fixes, carried state, and an explicit reset control.
[Friendship 7: what the next fix can tell us](17-mercury-coast.md) uses the
Mercury narrative to compare gravity-only coast against CWCV and CWCA.
[When a good innovation score hides a bad prediction](18-mercury-consistency.md)
compares NIS and position NEES over a grid of coast scenarios.
The [Mercury engineering view](mercury-engineering.md) adds epoch diagnostics,
phase coverage, and a larger crossed scenario grid.
[Scalar and vector gains](19-scalar-and-vector-gains.md) tests which added
coefficients improve held-out prediction on a three-axis bench.
[Nonlinear stiffness](20-nonlinear-process-covariance.md) derives the local
SDE, transition, and accumulated covariance on a nonlinear spring bench.
[Why precision adds](21-gaussian-information-fusion.md) compares independent
fusion, shared evidence, and square-root updates on an instrumented lab stage.

| Area | Covered here | Still to write |
| --- | --- | --- |
| Numerical foundations | Covariance and QR intuition | Rank-aware factors, conditioning, and log-density edge cases |
| Gaussian filters | Linear update and EKF comparison | Discrete versus continuous-discrete, covariance and square-root updates |
| Nonlinear integration | Axis rules, Hermite, conditional moments | Scaled unscented and higher-order rules; correlated and rotated reductions |
| Dynamics and observations | Scalar drift, CWCV/CWCA, held versus continuous noise, known inputs, orbit drift, changing diffusion | Orbit-filter replay, coordinate frames, wrapped residuals |
| Multiple models | Mixture moments and finite-state intuition | IMM, deterministic switching, and parallel estimators |
| Particle methods | Likelihood weights and zero evidence | Propagation, systematic resampling, and density estimates |
| Batch initialization | Whitened residuals and rank | Irregular multi-epoch fits and derivative verification |
| Verification | Analytic fixtures, reproducible plots, and trial-based uncertainty diagnostics | Cross-backend tolerances and calibration under an exact simulated model |

## Research backlog

- **First:** verify the small examples against hand calculations; record
  assumptions, expected values, and failure conditions with each one.
- **Next:** compare covariance and square-root methods as conditioning worsens.
  Compare EKF and cubature by error *and* observation-function evaluations.
- **Then:** compare simulated estimation errors with stated uncertainty.
  Record model mismatch separately from numerical or implementation error.
- **Later:** read up on higher-order quadrature, dependency reduction,
  continuous-discrete filtering, and switching models. Add each only when it
  answers a question the simpler baseline cannot.

These are teaching examples using synthetic quantities, not qualification
claims. Run a correctness check before timing anything. Record dimensions,
precision, tolerances, software versions, and hardware with any future timing.
