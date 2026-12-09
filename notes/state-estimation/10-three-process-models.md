# 10. Derive three process models from the same recipe

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, applied-math, reproducibility

[Series index](readme.md) · [Wiener models](07-wiener-motion-models.md) ·
[SDE-to-covariance derivation](09-derive-the-noise.md)

Use one laboratory motion stage in three experiments: a known drive,
a freely oscillating spring, and a damper with the drive on or off.
Hold the measurement model out of the comparison. The question is what
the **prediction** does between readings, not how a reading gets fused.
The separate civilian circular-orbit example in Part 8 remains a
deterministic prediction example; the spring here is not an orbit model.

## The recipe

For each case use $x=(p,v)^T$, with position in metres and velocity in
metres per second. Write $dp=v\,dt$ and add white forcing in $dv$:
$G=(0,1)^T$ and $dv=(\text{drift})\,dt+\sqrt{q}\,dW$.
Here $q$ is intensity in $\mathrm{m^2/s^3}$, not acceleration variance.
The second column of $\Phi(\tau)$ is the lagged influence
$g(\tau)=\Phi(\tau)G$ of a velocity kick. Then

$$
Q_d(T)=q\int_0^T
\begin{bmatrix}
g_p^2 & g_pg_v\\
g_pg_v & g_v^2
\end{bmatrix}\,d\tau.
$$

Derive $\Phi$ from the unforced equation, then integrate the three
distinct entries. Propagate any prior covariance as
$\Phi P\Phi^T+Q_d$; the formulas below concern the **new** covariance
from forcing in this interval.

## A. Driven stage: constant commanded acceleration

The deterministic equation is $\dot v=u$ with known constant $u$.
Thus $\bar p'=p+Tv+uT^2/2$ and $\bar v'=v+Tu$. From the homogeneous
equation, $\Phi=\left[\begin{smallmatrix}1&T\\0&1\end{smallmatrix}\right]$
and $g=(\tau,1)^T$. Integration gives the CWCV baseline:

$$
(Q_{pp},Q_{pv},Q_{vv})=q(T^3/3,\ T^2/2,\ T).
$$

The command moves the mean but does not add covariance if fully known.
If the command instead has one fixed uncertain offset $b$ with variance
$\sigma_b^2$, its error contribution is $b(T^2/2,T)^T$, so the interval
covariance from that offset alone is
$\sigma_b^2(T^4/4,\ T^3/2,\ T^2)$. This is a rank-one covariance.
If the same offset persists across readings, keep it in the state or
carry its correlation; treating it as independent each interval changes
the model. If acceleration itself is a **Wiener state** instead, there
is a third model (CWCA), whose velocity variance contribution is
$q_aT^3/3$ for known initial acceleration. Compare those three in the
[forcing plot](figures/process-forcing-variance.svg).

## B. Free oscillator: restoring force bends the drift

For a laboratory spring, $\dot v=-\omega^2p$. The unforced solution is
$p(t)=p_0\cos(\omega t)+v_0\sin(\omega t)/\omega$ and $v=\dot p$.
Reading off the effect of a kick to $v$ gives
$g=(\sin(\omega\tau)/\omega,\cos(\omega\tau))^T$. The integrated entries are

$$
\begin{aligned}
Q_{pp}&=\frac q{\omega^2}\left(\frac T2-\frac{\sin(2\omega T)}{4\omega}\right),\\
Q_{pv}&=\frac{q\sin^2(\omega T)}{2\omega^2},\\
Q_{vv}&=q\left(\frac T2+\frac{\sin(2\omega T)}{4\omega}\right).
\end{aligned}
$$

For example, substitute $\sin^2 x=(1-\cos 2x)/2$ to get the first
entry. At $\omega=1$, $T=\pi$ and $q=1$, both variances equal
$\pi/2$ and the cross term is zero. At a very short gap the spring
has little time to act and the expression tends to CWCV.

## C. Damped stage: driven and unpowered cases

Let $\dot v=-\lambda v+u$. Define
$h(T)=(1-e^{-\lambda T})/\lambda$. For known constant drive, the mean
is

$$
\bar v'=e^{-\lambda T}v+u h(T),\quad
\bar p'=p+h(T)v+u(T-h(T))/\lambda.
$$

Setting $u=0$ gives the unpowered case. The kick response is
$g=(h(\tau),e^{-\lambda\tau})^T$ in both cases as long as damping and
noise intensity are unchanged. Let $H=h(T)$ and
$J=(1-e^{-2\lambda T})/(2\lambda)$. Integrating the square of
$h(\tau)$ and using $\int h(\tau)h'(\tau)d\tau=H^2/2$ gives

$$
(Q_{pp},Q_{pv},Q_{vv})=q\left((T-2H+J)/\lambda^2,\ H^2/2,\ J\right).
$$

With $\lambda=q=1$, as the gap grows, velocity variance approaches
$1/2$ while position variance keeps growing. In contrast with the
spring, nothing restores position. The [dynamics plot](figures/process-model-variance.svg)
uses the same $q$ in all three models so their drift is the only change.

## Check and exercise

~~~shell
python3 examples/state-estimation/process_models_lab.py --out /tmp/process-models
python3 -m pytest -q tests/state-estimation
~~~

1. Set $\omega$ or $\lambda$ to zero and recover CWCV. For small nonzero
   rates, compare the direct formulas with the series used in the lab
   to avoid cancellation.
2. Compare equal one-second velocity variances from the three forcing
   assumptions in A. Move to a two-second gap: they grow by factors
   of 2, 4, and 8 respectively. A fit at one cadence need not transfer.
3. Switch the damper drive on and off without changing $q$ or $\lambda$.
   Verify identical predicted covariance but distinct predicted means.
   Then change $q$ deliberately and explain which physical assumption
   about the setup that represents.
4. If switching the dynamics at a **known** time, propagate each segment
   separately and carry earlier uncertainty through the later transition.
   If the mode itself is unknown, that is a different inference problem.

For the general method, see [Part 9](09-derive-the-noise.md) and
[Särkkä and Svensson, Ch. 4](https://www.cambridge.org/core/books/abs/bayesian-filtering-and-smoothing/discretization-of-continuoustime-dynamic-models/1FEE02E6D4CFE683F48CA64136DECF9D).
