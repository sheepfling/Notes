# 21. Why precision adds: Gaussian fusion without counting twice

> Type: reference
> Status: needs-review
> Updated: 2026-12-10
> Tags: state-estimation, information-form, covariance, qr

[Series index](readme.md) · [Kalman and covariance](01-kalman-and-covariance.md) ·
[Batch estimation](05-batch-estimation-and-tests.md)

Two instruments read the position of a stage on a lab bench. The first reports
10 m with a standard deviation of 1 m; the second reports 12 m with a standard
deviation of 2 m. If their errors are independent, the answer is **10.4 m with
a standard deviation of 0.89 m**. Averaging the two numbers would give 11 m.
Why does the first reading get four times the weight, and when would that
weighting be wrong?

## 1. Start with independent evidence

Write each reading or estimate as $z_i = H_i x + e_i$, where $x$ is the
unknown state, $H_i$ maps it to the coordinates actually reported, and
$e_i$ is zero-mean Gaussian noise with covariance $C_i$. When the evidence
is independent conditional on $x$, its likelihoods multiply, so their
negative logs add. Ignoring constants, the sum is

$$
\tfrac12 \sum_i (H_i x-z_i)^\top C_i^{-1}(H_i x-z_i)
= \tfrac12 x^\top Yx - x^\top y + \text{constant},
\quad
Y=\sum_i H_i^\top C_i^{-1}H_i,\quad
y=\sum_i H_i^\top C_i^{-1}z_i.
$$

Setting the gradient to zero gives $Y\hat x=y$. If the observations identify
every coordinate, the covariance is $Y^{-1}$. This is an information-form
update, not a prediction step. There's no prior in this first example; a
proper Gaussian prior would supply one extra quadratic.

For the bench, $H_i=1$, so $Y=1+1/4=1.25$, $y=10+12/4=13$, and
$\hat x=13/1.25=10.4$. The variance is $0.8\,\mathrm{m}^2$. Top-left block
accumulation is a shortcut when $H_i$ selects a leading subset. The lab
uses $H_i$ explicitly, so a reading can select any coordinate or linear
combination of coordinates.
For example, with state $(p,v)$ a position-only instrument uses $H=[1,0]$.
It can still move the velocity estimate if the existing covariance couples
position and velocity. In the runnable example, adding a 12 m position
reading to $(10\,\mathrm{m},3\,\mathrm{m/s})$ moves the estimate to
$(11\,\mathrm{m},3.5\,\mathrm{m/s})$ through that coupling.

Use the same epoch, frame, and units. When discarding coordinates from a
Gaussian, take the appropriate covariance submatrix **before** inversion.
Slicing an already-inverted covariance generally gives conditional
precision rather than the precision of the marginal you meant to fuse.

## 2. Keep common error, repeated evidence, and common priors separate

Now retain the original two variances, but set the cross-covariance to
$0.5\,\mathrm{m}^2$. Stack the observations and maps, and replace the block
diagonal covariance with the full joint covariance:

$$
z=\begin{bmatrix}10\\12\end{bmatrix},\quad
H=\begin{bmatrix}1\\1\end{bmatrix},\quad
C=\begin{bmatrix}1&0.5\\0.5&4\end{bmatrix}.
$$

The same quadratic now has $Y=H^\top C^{-1}H$ and $y=H^\top C^{-1}z$.
The weights change to $7/8$ and $1/8$, yielding **10.25 m**, with variance
**0.9375 m²**. The noisier reading supplies less distinct information than
it did when its error was independent.

For a clearer view of the effect, give *both* readings variance
$\sigma^2=1\,\mathrm{m}^2$ and let $\rho$ be their error correlation.
The equal-weight mean then has

$$
\operatorname{Var}\left[(z_1+z_2)/2\right]
= \tfrac14\left(\sigma^2+\sigma^2+2\rho\sigma^2\right)
= \tfrac12\sigma^2(1+\rho).
$$

At $\rho=0.8$ the variance is $0.9\,\mathrm{m}^2$, not the
$0.5\,\mathrm{m}^2$ reported under independence. At $\rho=1$ there is no
variance reduction. The plot's right endpoint is the analytic limit, not
a call to the Cholesky solver on a singular covariance.

![Actual variance rises with correlation; the independent estimate reports a flat 0.5 square metres and covariance intersection gives a flat bound of 1.](figures/fusion-variance.svg)

These cases call for different fixes:

- **Same reading twice.** If provenance identifies a duplicate, drop the
  duplicate. Repeating `10 ± 1 m` to the naive routine produces
  `10 ± 0.71 m` without acquiring any evidence. Distinct observations merely
  having the same numeric value are not duplicates.
- **Same prior, different updates.** If $p_1(x)\propto p_0(x)L_1(x)$ and
  $p_2(x)\propto p_0(x)L_2(x)$ with conditionally independent likelihoods,
  joint fusion is proportional to $p_1p_2/p_0$, not $p_1p_2$. Subtract
  the prior's $Y_0$ **and** $y_0$ exactly once. For example, a prior of
  10 m with variance 4 m² and two independent 1 m² readings at 10 and
  12 m give precision $2.25\,\mathrm{m}^{-2}$, not $2.5\,\mathrm{m}^{-2}$.
  This identity doesn't remove other hidden overlaps or restore a lost
  cross-covariance.
- **Unknown correlation.** For two consistent estimates of the same full
  state, covariance intersection (CI) combines information with a
  convex weight: $Y_{\rm CI}=wY_1+(1-w)Y_2$ and
  $y_{\rm CI}=wy_1+(1-w)y_2$. This avoids claiming the precision gains of
  independent evidence when the dependence is unknown. The equal-variance
  plot uses $w=1/2$ for an illustrative bound, not an optimized weight.
  In a multivariate application one might choose $w$ using the trace
  or log determinant of the fused covariance. CI is not a cure for
  biased inputs or underestimated input uncertainties.

## 3. Keep a square root when computing the update

Nothing about the measurement model changes here. Factor the same joint
covariance as $C=LL^\top$. Solve triangular systems to whiten the model:
$A=L^{-1}H$, $b=L^{-1}z$. Instead of forming $Y=A^\top A$, compute
$A=QR$ with a thin QR decomposition:

$$
R\hat x=Q^\top b,\qquad Y=R^\top R,\qquad
P=R^{-1}R^{-\top}.
$$

Retain $R$ and $d=Q^\top b$ when possible. To append an **independent**
batch, whiten the new rows and take QR of $[R;\,A_{\rm new}]$, applying the
same orthogonal transform to $[d;\,b_{\rm new}]$. The dropped rows represent
residual energy independent of $x$. For known cross-correlation between old
and new readings, don't append as if independent: whiten the joint system,
or derive a conditional update that retains the dependence. The reference
code uses NumPy solves for portability; a performance implementation can
use dedicated triangular solves.

The example also makes two columns of a whitened design nearly identical.
In exact arithmetic $\kappa_2(A^\top A)=\kappa_2(A)^2$. In one float64
run (NumPy 2.5.5 on macOS ARM64), the Euclidean errors against the known
solution were:

| Column spacing | $\kappa_2(A)$ | Normal equations | QR |
| ---: | ---: | ---: | ---: |
| `0.1` | `24.5` | `3.17e-14` | `4.97e-16` |
| `1e-5` | `2.45e5` | `1.17e-7` | `6.74e-12` |
| `1e-9` | `2.45e9` | rejected | `6.47e-8` |

These are illustrative, not tolerance targets. At the smallest spacing,
forming the normal matrix loses numerical rank, so the baseline refuses
to report an estimate rather than returning an unreliable covariance.
The QR number in the table is for the **mean solve**. At that spacing the
precision factor still works for the solve, but converting it to a dense
covariance can lose the weak covariance eigenvalue to rounding; the lab
rejects that materialization. QR doesn't make an unidentifiable problem
identifiable, and it doesn't fix bad assumptions
about independence. Keep those failures separate when comparing results.

## Reproduce and try it

From the repository root, with Python 3.10+ and a compatible NumPy:

```sh
python -m pip install numpy pytest
python examples/state-estimation/fusion_lab.py --out /tmp/fusion-lab
python -m pytest tests/state-estimation/test_fusion_lab.py
```

The [lab](../../examples/state-estimation/fusion_lab.py) writes an analytic
CSV and the SVG above. The solver checks the covariance in dimensionless correlation units before
Cholesky, rejecting eigenvalues at or below a small numerical rank tolerance.
It also rejects underdetermined designs rather than adding jitter. The teaching
baseline deliberately rejects nonzero observations that would enter the scaled
dot product as subnormals, even if an individual case would give a representable
answer. It is not a general-purpose solver for arbitrary dynamic ranges.
Try changing the
cross-covariance in the first fixture: can you predict both weights before
running it? Then remove the joint covariance and see how far the independence
assumption moves the result. Finally, compare the incremental QR factor
against a single batch using the same independent evidence.

## References

- Särkkä and Svensson, [*Bayesian Filtering and Smoothing*, 2nd ed.](https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf).
- Bar-Shalom and Campo, [“The effect of the common process noise on the two-sensor fused-track covariance”](https://doi.org/10.1109/TAES.1986.310815), 1986. The common-noise mechanism is relevant even when instruments are different.
- Julier and Uhlmann, [“A non-divergent estimation algorithm in the presence of unknown correlations”](https://ieeexplore.ieee.org/document/609105), 1997.
