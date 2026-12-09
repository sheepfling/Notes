# 6. When to integrate a linear variable instead of sampling it

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, applied-math, numerical-integration

[Series index](readme.md) · [Run the experiments](lab.md)

If a calibration model is nonlinear in one variable and linear in another,
sampling both variables is not always useful. But throwing away the linear
variable also throws away its uncertainty. Integrate it out first when you
know its conditional moments, then apply a numerical rule to what remains.

## Derivation

Write the ideal reading as Y = a(U) + B(U)V + ε. Take ε to be independent,
with zero mean and covariance R. Conditional on U = u, suppose V has
mean m(u) and covariance P(u). Then

```text
μ(u) = E[Y | U=u]   = a(u) + B(u)m(u)
Σ(u) = Cov[Y | U=u] = B(u)P(u)B(u)ᵀ + R
E[Y]               = E[μ(U)]
Cov(Y)             = Cov(μ(U)) + E[Σ(U)]
```

For the last identity, split Y − E[Y] into Y − μ(U) and μ(U) − E[Y].
Their cross terms vanish because E[Y − μ(U) | U] = 0. The first term
contributes average within-conditional covariance; the second captures
spread between the conditional means.

If (U,V) are jointly Gaussian and Cov(U) is invertible, the conditional
mean of V is affine in u, and the conditional covariance is the Schur
complement of the U block. Independence is not required. If the transform
depends only on U, use its marginal outright. If the transform depends
linearly on V given U, retain the conditional contribution above.
Neither reduction guarantees that the remaining quadrature is accurate.

## Synthetic example

Use independent standard normals U and V. Let the reading be

```text
Y = U² + (1 + βU)V + ε,     Var(ε) = R.
```

Here μ(u) = u² and Σ(u) = (1 + βu)² + R. Since E[U²] = 1 and E[U⁴] = 3,

```text
E[Y] = 1
Var(Y) = (3 − 1) + (1 + β² + R) = 3 + β² + R.
```

The cross-covariance Cov(V,Y) = E[1 + βU] = 1, while Cov(U,Y) = 0.
These moments describe a Gaussian approximation to the joint law. They
are not a claim that the actual nonlinear posterior is Gaussian.

| Approximation | Its predicted variance | What it misses |
| --- | ---: | --- |
| Full third-order axis cubature | 2 + R | Every node has UV = 0; its fourth moment is also wrong. |
| Conditional integration, two nodes for U | 1 + β² + R | U² is constant at the two nodes. |
| Conditional integration, Hermite, B frozen at the mean | 3 + R | The variation of B(U) adds β². |
| Conditional integration, three-point Hermite | 3 + β² + R | Exact for these moments, not for arbitrary functions. |

The first row follows from the four equally weighted nodes
(±√2, 0) and (0, ±√2). The last row follows because the remaining
integrands have degree at most four, within the three-point rule's
degree-five exactness for a standard-normal integral.

![Innovation variance versus interaction strength](figures/conditional-cubature.svg)

At β = 1 and R = 0.5, the exact answer is 4.5. The full axis rule and
two-node conditional rule each give 2.5, for **different reasons**.
Vary β to see that agreement disappear.

## Read and try

- [Särkkä and Svensson, *Bayesian Filtering and Smoothing*](https://users.aalto.fi/~ssarkka/pub/bfs_book_2023_online.pdf):
  see Corollary 9.17 and compare its conditional-moment decomposition.
- [Arasaratnam and Haykin (2009), *Cubature Kalman Filters*](https://doi.org/10.1109/TAC.2009.2019800):
  compare the spherical-radial rule's points and polynomial degree.
- Try β = 0. Explain why freezing the coefficient is now exact but
  two-node quadrature still misses variance. Next replace u² by u:
  predict which remaining integrals become exact with two nodes
  before editing the experiment.
