# 2. A nonlinear reading can change uncertainty without moving the mean

> Type: reference  
> Status: needs-review  
> Updated: 2026-12-09  
> Tags: state-estimation, applied-math

[Series index](readme.md) · [Next: continuous time](03-continuous-time.md)

Imagine an instrument whose output depends on the square of a zero-centered
calibration offset. The output may tell you the offset’s magnitude while
providing no way to tell its sign.

Let X be standard normal and z = X² + ε, with independent ε of mean zero
and variance 1/4. The exact predicted reading has mean 1 and variance
3 − 1 + 1/4 = 9/4, since E[X⁴] = 3. The first-order EKF linearization
at zero has slope zero, yielding predicted mean 0 and innovation variance
1/4. A one-dimensional third-order spherical-radial rule evaluates X at
±1 with equal weights: it gets the mean right and still predicts variance
1/4. Three-point Gauss–Hermite in the standard-normal convention evaluates
at 0 and ±√3 with weights 2/3 and 1/6 each, recovering both exact moments
for this polynomial.

Even the exact Cov(X, X²) is zero by symmetry. A linear-gain update therefore
cannot express what the reading teaches about magnitude. If the noise is
Gaussian, the posterior for z = 2 remains symmetric but has two modes.

## Read and investigate

- [Julier and Uhlmann (2004), *Unscented Filtering and Nonlinear Estimation*](https://ieeexplore.ieee.org/document/1271397):
  compare deterministic point selection with linearization. Record whether
  mean and covariance weights differ and whether any weights are negative.
- [Arasaratnam and Haykin (2009), *Cubature Kalman Filters*](https://doi.org/10.1109/TAC.2009.2019800):
  study why the spherical-radial rule uses 2n points in n dimensions.
- [Särkkä and Svensson, Gaussian integration](https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf):
  compare cubature and Gauss–Hermite. Product quadrature uses rⁿ points for
  r nodes per dimension.
- Next experiment: add an independent, unused nuisance variable. Reducing
  the integral is exact when the observation ignores that variable, but
  the numerical rule before and after reduction need not produce identical
  moments. Also test a conditional linear term with a coefficient that
  varies across the nonlinear variable before assuming one Jacobian suffices.
