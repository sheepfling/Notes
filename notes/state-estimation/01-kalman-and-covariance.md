# 1. What one noisy reading should change

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, applied-math

[Series index](readme.md) · [Next: nonlinear measurements](02-nonlinear-measurements.md)

Imagine a temperature reading with an uncertain additive probe bias. Treat
temperature and bias as two coordinates with an independent prior. Even though
they start independent, a measurement of their sum links them: a larger
temperature estimate can be offset by a smaller bias estimate.

For a prior mean m, covariance P, linear observation H, and independent
noise covariance R, the innovation is r = z − Hm. Its covariance is
S = HPHᵀ + R. Solve for the gain K from KS = PHᵀ rather than explicitly
forming S⁻¹. Then m⁺ = m + Kr. In covariance form, the Joseph update is

```text
P⁺ = (I − KH) P (I − KH)ᵀ + K R Kᵀ.
```

A square-root implementation instead stores a factor L with P = LLᵀ.
For prediction, with P = LLᵀ and Q = GGᵀ, the columns of [FL, G] describe
the predicted covariance. A QR factorization of the transpose triangularizes
those columns without first forming the covariance product. Compare the
reconstructed covariance, not the signs of individual factor entries.

## Check by hand

Use m = (20, 0), P = diag(4, 1), H = [1, 1], R = 1, and z = 23.
Then r = 3, S = 6, K = (2/3, 1/6)ᵀ, and m⁺ = (22, 0.5).
The posterior covariance is

```text
[ 4/3  −2/3 ]
[−2/3   5/6 ].
```

The negative covariance is the temperature–bias tradeoff made explicit.
For a regression suite, add a singular **prior** with nonsingular S
(which is still a valid update) and a singular **innovation** without an
explicit support-aware update rule (which should not silently succeed).

[Open the plot](figures/kalman-coupling.svg) · [Regenerate or change inputs](lab.md)

## Read and investigate

- [Kalman (1960), *A New Approach to Linear Filtering and Prediction Problems*](https://doi.org/10.1115/1.3662552):
  start with the state and error-covariance recursions.
- [Särkkä and Svensson, *Bayesian Filtering and Smoothing*](https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf):
  compare the conditioning derivation with square-root forms.
- Next experiment: match the hand result in covariance and factor forms, then
  stress both with covariance eigenvalues spanning several orders of magnitude.
