# 5. Can the readings identify what you’re fitting?

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, applied-math

[Series index](readme.md)

A bench calibration can fit gain and offset together, provided it includes
enough variation in the known inputs. With a differentiable predicted
reading h(θ), independent Gaussian noise blocks, and a noise covariance
factor L, whiten each residual by solving Lr = z − h(θ). Minimize half the
sum of squared whitened residuals. QR or SVD on the whitened Jacobian helps
diagnose rank without squaring the condition number in the normal equations.

## Check by hand

Fit y = a + bx with independent unit-variance readings y = 1 and y = 5 at
x = −1 and x = +1. The solution is a = 3 and b = 2. The design matrix
columns are orthogonal with squared norm 2, so the parameter covariance is
diag(1/2, 1/2) under known noise variance. Repeat both measurements at x = 0:
the data still inform a, but contain no information about b. A numerical
answer for b is not evidence that the experiment identified it.

[Open the plot](figures/calibration-spacing.svg) · [Regenerate or change inputs](lab.md)

## Read and investigate

- [Moré (1978), *The Levenberg–Marquardt Algorithm: Implementation and Theory*](https://doi.org/10.1007/BFb0067700):
  study damping and scaling when moving from linear calibration to nonlinear
  curve fitting.
- [LAPACK Users’ Guide: Linear Least Squares](https://www.netlib.org/lapack/lug/node27.html):
  distinguish full-rank methods from rank-deficient ones.
- Next experiment: gradually bring the two input settings together and record
  singular values, fitted parameters, and uncertainties. For nonlinear fits,
  label an inverse-information covariance as a local approximation.

## What counts as verification?

1. **Analytic accuracy:** compare with independently calculated answers and
   record tolerances.
2. **Implementation agreement:** compare two backends on identical cases.
   Agreement is not an independent accuracy oracle.
3. **Statistical calibration:** compare stated uncertainty with realized error
   over many synthetic runs under known assumptions.
4. **Performance:** report latency, throughput, and model-call counts only
   after accuracy and failure behavior have been checked.
