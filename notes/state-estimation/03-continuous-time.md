# 3. How much uncertainty accumulates between readings?

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, applied-math

[Series index](readme.md) · [Next: mixtures and particles](04-mixtures-and-particles.md)

A sensor offset that wanders during a long gap ought to be less certain
than it is after a short gap. For a linear continuous-time system
dx = Ax dt + G dW with independent unit Wiener increments, the interval
transition is Φ = exp(AΔt). Its process-noise covariance is

```text
Qd = ∫₀^Δt exp(Aτ) G Gᵀ exp(Aᵀτ) dτ.
```

The matrix GGᵀ is noise intensity, with covariance-per-time units.
Qd is the covariance accumulated across the entire interval. Do not use
a continuous intensity as a per-step variance without converting it.

## Check by hand

For a scalar calibration offset with A = 0 and noise intensity
0.04 units²/s, a 0.5 s gap adds 0.02 units²; a 3 s gap adds 0.12 units².
Split the 3 s into 1 s and 2 s and obtain the same total. In the matrix
case that composition also transforms the earlier interval covariance
through the later transition before adding the later interval contribution.

[Open the plot](figures/interval-noise.svg) · [Regenerate or change inputs](lab.md)

## Read and investigate

- [Van Loan (1978), *Computing Integrals Involving the Matrix Exponential*](https://doi.org/10.1109/TAC.1978.1101743):
  the [Cornell technical report](https://ecommons.cornell.edu/entities/publication/cba38b2e-6ad4-45e6-8109-0a019fe5114c) is an open alternative.
  Derive a block-exponential discretization, then check it against the scalar
  case and the interval-composition identity.
- [Särkkä and Svensson, continuous-time dynamic models](https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf):
  compare drift integration with uncertainty propagation for nonlinear models.
- Next experiment: check zero-duration behavior, irregular sampling, and
  convergence as integration tolerances tighten. A negative interval is
  not a recipe for undoing process noise or doing Bayesian smoothing.
