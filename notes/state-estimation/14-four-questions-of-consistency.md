# 14. Four questions of statistical consistency

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: estimation, uncertainty, monte-carlo

[Series index](readme.md) · [Phase innovation dashboard](13-innovations-by-phase.md)

A near-unit mean NIS tells you how large the recorded residuals were relative
to the filter's reported uncertainty. It doesn't tell you whether the
residuals arrive in streaks, whether the prior interval contains truth, or
how many meters the estimate missed by. Ask all four questions.

## Work one residual sequence by hand

For the bench's scalar readout, the innovation is
$\nu_k=y_k-\hat p_k^-$ and its modeled variance is $S_k=P_{pp,k}^-+R$.
The standardized innovation is $z_k=\nu_k/\sqrt{S_k}$, so NIS is $z_k^2$.
With a correctly specified linear Gaussian filter, correct initialization,
and a fixed measurement schedule, these observed standardized innovations
are independent standard normals. Then each squared value is $\chi^2_1$;
a sum of $m$ independent squared values is $\chi^2_m$. These are reference
laws under the stated model, not confidence intervals for this bench.
The truth is a fixed deterministic trajectory; changing seeds changes
readout noise, not the plant, initialization distribution, or fault scenario.

Compare `+ + + + - - - -` and `+ - + - + - + -`, with each symbol equal to
±1. Both have mean zero, mean NIS one, and no values outside ±2. Center
the observed residuals by their mean and divide the sum of adjacent
products by the sum of all observed squared deviations. The first numerator
is $6-1=5$; the second is $-7$. The denominator is 8 in both cases:
lag-one autocorrelation is **+0.625 vs. −0.875**.

In the replay, adjacency means **one scheduled 0.2 s tick**, not the next
observed fix. A missing sample breaks the pair, and no pair crosses a
phase, reset boundary, or trial. The denominator still uses every observed
residual in that phase, including singletons. Zero residual spread or no
valid pairs makes the estimate undefined, not zero. Lag one is a useful
diagnostic, not a test of all temporal dependence.

Even under an iid null, centering a short window shifts this estimator.
Write $a_i=z_i-\bar z$ and $D=\sum a_i^2$. Since $\sum a_i=0$, the
sum of $a_i a_j/D$ over all ordered distinct pairs is −1. Under iid,
nondegenerate observations conditional on a fixed mask, exchangeability
makes the mean per pair $-1/[m(m-1)]$ for $m$ observed values. The reference
mean with $b$ eligible pairs is $-b/[m(m-1)]$, not exactly zero. For the
gapped free-spring phase below, $m=12$ and $b=10$, giving −0.076. A
bootstrap CI for the empirical statistic is not a calibrated whiteness test.

## Measure error and coverage independently

At every scored prediction, including inside observation gaps, the bench
provides truth. Position error is $e_k=\hat p^-_k-p_k$ in meters. Compare:

- **Prior interval coverage:** count
  $|e_k|\leq 1.96\sqrt{P^-_{pp,k}}$. This is coverage of latent position,
  not coverage of the noisy next measurement (which would use $S_k$).
- **Prior RMSE:** $\sqrt{\operatorname{mean}(e_k^2)}$ in meters. A wide
  interval can cover well even when the absolute errors are large.

The phase summary computes NIS, lag one, coverage fraction, and mean
squared error within each **trial**. It averages those trial summaries
and takes the square root *after* averaging MSE. Its 95% percentile
bootstrap interval resamples entire trials, keeping all timestamps together.
For reset-minus-carry differences it resamples the same seed indices on
both sides. This preserves readout pairing and within-run correlation.
Intervals are pointwise, approximate, conditional on this fixed scenario and
frozen tuning, and not simultaneous across the tables. Small trial counts
or degenerate coverage can make percentile intervals uninformative.

There is also a separate **fixed-clock** coverage result: pick one clock
first, and score one binary outcome per independent trial. With $n$ trials
and coverage fraction $\hat p$, the Wilson interval is

$$
\frac{\hat p + z^2/(2n) \;\pm\;
z\sqrt{\hat p(1-\hat p)/n + z^2/(4n^2)}}{1+z^2/n},
\qquad z=\Phi^{-1}(0.975).
$$

The interval estimates the probability of covering this bench truth at
that clock. The nominal 95% coverage used for a *position interval* and the
95% confidence level of the *coverage estimate* answer different questions.
Don't combine three clocks into one binomial sample or interpret an interval
containing a reference value as validation.

## What the bench does

Both protocols see the same readout draws and dropout mask. The continuous
protocol carries its state and covariance while the reset protocol starts
from the first usable fix in each window. Neither scores the reset primer.
This leaves 24 predictions per phase and trial in both protocols. With
dropouts the free-spring phase has 12 fixes and 10 adjacent pairs; coverage
and error still use all 24 predictions. Tuning comes from the existing
regular-fix replay, using seeds disjoint from all evaluation seeds.

For 128 readout seeds starting at 0, with 999 bootstrap draws:

| Gapped bench query | Result | Pointwise 95% interval |
| --- | ---: | ---: |
| CWCA carry, free-spring mean NIS | 1.018 | 0.964–1.074 |
| CWCA carry, free-spring lag one | 0.028 | −0.008–0.065 |
| CWCA carry, free-spring position RMSE | 2.849 m | 2.577–3.135 m |
| Scheduled carry, position coverage at 12 s | 128/128 | 97.1–100% |
| Scheduled reset, position coverage at 12 s | 34/128 | 19.7–34.8% |

This evaluates the same synthetic bench as Part 13, but it excludes the
primers and uses more trials, so the point estimates needn't match.
CWCA's mean NIS is near one, yet the position errors can still be large.
At 12 s no observation arrives; position coverage can still distinguish
these two protocols. In this case resetting threw away useful state and
made an uncertain velocity guess; high coverage alone wouldn't establish
that the carried estimate is accurate. Consult RMSE, the reported scales,
and the coverage outcomes together.

## Reproduce and explore

From the repository root, use Python 3.10 or newer and install pytest for
the regression tests (the lab uses only the standard library):

~~~shell
python3 -m pip install pytest
python3 examples/state-estimation/consistency_lab.py --out /tmp/consistency
python3 -m pytest -q tests/state-estimation
~~~

Open `same-nis.svg` and `bench-fixed-clock-coverage.svg`. The latter uses
three preselected clocks, not a continuous coverage curve. Its Wilson intervals
are also in `fixed-clock-coverage.csv`. The remaining CSVs hold phase counts,
estimates and bootstrap CIs, and paired reset-minus-carry results. Use the
pair count before interpreting lag one; use observed-count and prediction
count before comparing NIS with RMSE. Try another nonoverlapping seed block
with `--seed 512`. To study frequentist calibration under an exact model
instead, design a separate exercise that resamples the initial state and
process noise from the same law the filter assumes.

Next: [what persists?](15-what-persists.md) changes where the noise enters
and derives a different covariance before any measurements are processed.

Further reading: [Särkkä and Svensson, Bayesian Filtering and Smoothing][bfs]
(linear Gaussian filtering), and [the original Wilson score interval][wilson].

[bfs]: https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf
[wilson]: https://doi.org/10.1080/01621459.1927.10502953
