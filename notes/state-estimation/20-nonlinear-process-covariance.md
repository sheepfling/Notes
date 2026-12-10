# 20. Nonlinear stiffness: drift, transition, and process covariance

> Type: reference
> Status: needs-review
> Updated: 2026-12-10
> Tags: state-estimation, sde, process-noise, verification

[Series index](readme.md) ·
[Integrated white-noise models](07-wiener-motion-models.md) ·
[Gravity-only coast](17-mercury-coast.md) ·
[Scalar and vector gains](19-scalar-and-vector-gains.md)

This chapter works through a nonlinear process model for a three-axis
laboratory spring. It compares a linear spring, a shared nonlinear stiffness,
and three independent nonlinear stiffnesses. It does not implement or
validate an aerodynamic or launch/reentry model.

## 1. Establish the drift

Let the state be $x=(p,v,g)$, with position $p$, velocity $v$, and static
stiffness parameters $g$. The command $u$ is known over each sample interval.
The mapping $B$ has shape $3\times n_g$: it is a column of ones for a scalar
coefficient, the identity for three independent coefficients, and has zero
columns for the linear spring. Write $(Bg)_i=h_i$. With $\odot$ denoting
elementwise multiplication, the drift is

$$
f(x,u)=
\begin{bmatrix}
v\\ u-kp-dv-(Bg)\odot p^{\odot3}\\ 0
\end{bmatrix}.
$$

The constant $k$ has units of inverse seconds squared, $d$ has units of
inverse seconds, $u$ is acceleration, and each $g$ has units of inverse
squared meters times inverse seconds squared. In the nonlinear bench the
cubic restoring term stiffens the spring as the displacement grows. The
mean equation does not require setting the gain variance to zero.

## 2. Linearize along the predicted mean

Perturb $p$, $v$, and $g$ independently. The cubic term gives
$-3\,\mathrm{diag}((Bg)\odot p^{\odot2})\,\delta p$
and $-\mathrm{diag}(p^{\odot3})B\,\delta g$. Hence the local drift
Jacobian along the nominal numerical solution $\bar x(t)$ is

$$
A(t)=
\begin{bmatrix}
0&I&0\\
-kI-3\,\mathrm{diag}((B\bar g)\odot\bar p^{\odot2})
 &-dI&-\mathrm{diag}(\bar p^{\odot3})B\\
0&0&0
\end{bmatrix}.
$$

Near zero displacement the additional gain term is weak: its local
sensitivity scales as the cube of displacement. A quiet trace may fit
well even when it tells us very little about stiffness. This is the
nonlinear counterpart of the rank deficiency in Chapter 19.

## 3. Propagate old and new uncertainty

Use standard Brownian motion $W_t$ on three axes with acceleration spectral
density $q$ in squared meters per cubic second. Let $L$ insert the noise
into the velocity rows. The local error satisfies

$$
d\delta x=A(t)\delta x\,dt+\sqrt q\,L\,dW_t .
$$

Define $\Phi(t,s)$ by $\partial_t\Phi(t,s)=A(t)\Phi(t,s)$ and
$\Phi(s,s)=I$. The solution at the next sample $t$ is an inherited error
plus the stochastic integral of each intervening kick:

$$
\delta x(t)=\Phi(t,t_0)\delta x(t_0)
  +\int_{t_0}^t\Phi(t,s)\sqrt q\,L\,dW_s.
$$

The future Brownian increments are independent of the starting error.
By the Itô isometry, the interval adds the covariance

$$
Q(t)=\int_{t_0}^t\Phi(t,s)LqL^\top\Phi(t,s)^\top\,ds .
$$

Differentiate with respect to the upper time: the integrand at $s=t$
contributes $LqL^\top$, and the two transition factors contribute $AQ$
and $QA^\top$. This gives a convenient system to integrate with the mean:

$$
\dot\Phi=A\Phi,\quad \Phi(t_0)=I,\qquad
\dot Q=AQ+QA^\top+LqL^\top,\quad Q(t_0)=0.
$$

Then $P^-=\Phi P^+\Phi^\top+Q$. The $Q$ gain rows and columns are
zero because the gains are static and no noise enters those rows. The
$\Phi P^+\Phi^\top$ contribution still transfers gain uncertainty into
position and velocity. Dropping that contribution wrongly treats unknown
coefficients as known. For a constant $A$ this integral reduces to the
usual block-exponential result; with CWCV or CWCA the polynomial impulse
responses give the closed forms in Chapter 7. Chapter 17 integrates the
equivalent equation directly for total covariance in the gravity-only case.

The derivation is exact for the linearized error model. The Gaussian
approximation need not remain accurate if the state uncertainty grows large
enough to sample markedly different spring stiffnesses.

## 4. Update, withhold, and check

The sensor observes position with isotropic variance $R=\sigma^2 I$.
The common linear measurement update uses $H=[I\;0\;0]$ and the Joseph
covariance form. The numerical reference uses an adaptive integrator,
independent of the filter’s RK4 integrator. The estimator assimilates
16 seconds of fixes and predicts for 8 seconds without updates, using the
known lab command. There is no NIS in that holdout window.

At 2.5 cm readout noise, across 24 paired trials:

| True stiffness | Linear RMSE (m) | Scalar RMSE (m) | Vector RMSE (m) |
| --- | ---: | ---: | ---: |
| Shared cubic stiffness | 1.1030 | 0.0030 | 0.0052 |
| Distinct cubic stiffnesses | 1.2027 | 0.2459 | 0.0047 |

The ranking was the same at 7.5 cm readout noise. In the split case the
scalar model's training NIS per dimension was 31.55 versus 0.97 for the
vector model at 2.5 cm noise. In the matched cases holdout NEES can be low:
the reference does not have the acceleration disturbances the filter allows
for. These are bench results under chosen excitation and noise assumptions.

![Holdout error with shared stiffness](figures/nonlinear-shared-0.025.svg)

![Holdout error with different stiffness by axis](figures/nonlinear-split-0.025.svg)

## Verification and reproduction

The tests compare the Jacobian with centered differences, recover the linear
block-exponential covariance, verify half-step composition, and confirm
that holdout fixes never update the estimate. Composition obeys
$Q_{20}=\Phi_{21}Q_{10}\Phi_{21}^\top+Q_{21}$, not $Q_{10}+Q_{21}$.

From the repository root, with Python, NumPy, SciPy, and pytest installed:

    python3 examples/state-estimation/nonlinear_spring.py --out /tmp/spring
    python3 -m pytest -q tests/state-estimation/test_nonlinear_spring.py
