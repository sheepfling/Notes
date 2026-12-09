# 4. When one mean is not a useful answer

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, applied-math

[Series index](readme.md) · [Next: batch estimation](05-batch-estimation-and-tests.md)

Suppose a device runs in two calibration modes, with equally plausible
offset means −2 and +2 and within-mode variance 1. The mixture has mean 0
and variance 5: 1 from within the two modes and 4 from their separation.
A Gaussian with those moments summarizes the spread but loses the two
distinct explanations. Use a mixture when preserving them matters.

The generic switching-model research question is whether the mode is known,
independent over time, or persistent. Start with a two-state Markov chain and
an exact forward recursion on the discrete mode. Only then compare approximate
methods that replace within-mode distributions with Gaussians.

## Check by hand

Give two particles at −1 and +2 equal prior weights. Let their likelihoods
for one observation be 1/5 and 4/5. The evidence is 1/2, the posterior weights
are 1/5 and 4/5, the mean is 7/5, and the population variance is 36/25.
Normalize in log space for tiny nonzero likelihoods. All-zero likelihoods mean
the posterior under that model is undefined; equal weights would conceal it.

[Open the plot](figures/two-modes.svg) · [Regenerate or change inputs](lab.md)

## Read and investigate

- [Särkkä and Svensson, *Bayesian Filtering and Smoothing*](https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf):
  connect discrete and Gaussian filtering through the shared Bayes recursion.
- [Doucet and Johansen, *A Tutorial on Particle Filtering and Smoothing*](https://web-static-aws.seas.harvard.edu/courses/cs281/papers/doucet-johansen.pdf):
  read the importance weighting and resampling treatment.
- Next experiment: compare a particle approximation with exact finite-state
  enumeration. For deterministic resampling comparisons, supply identical
  random offsets, not merely identical seed integers. Compare statistical
  error across repeated runs separately.
