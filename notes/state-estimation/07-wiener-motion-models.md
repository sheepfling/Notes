# 7. Constant velocity, constant acceleration, and two meanings of discrete noise

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, applied-math, reproducibility

[Series index](readme.md) · [Interval-noise background](03-continuous-time.md)

A lab stage has a position encoder but no velocity or acceleration sensor.
Should we estimate velocity alone, or carry acceleration as part of the state?
Once that is decided, should uncertainty act continuously or change only at
discrete times? Those are two independent choices. All four combinations below
use the same linear Kalman measurement update.

## Two continuous-time models

Let $W$ be scalar Brownian motion with increment variance $\Delta t$.
The intensity $q$ refers to the highest derivative stored in the state.

| Model | State | SDE | Units of $q$ |
| --- | --- | --- | --- |
| Continuous-white-noise constant velocity (CWCV) | $(p,v)$ | $dp=v\,dt,\;dv=\sqrt{q}\,dW$ | $\mathrm{m^2/s^3}$ |
| Continuous-white-noise constant acceleration (CWCA) | $(p,v,a)$ | $dp=v\,dt,\;dv=a\,dt,\;da=\sqrt{q}\,dW$ | $\mathrm{m^2/s^5}$ |

“Constant” describes the no-noise model. In CWCV, velocity wanders; in
CWCA, acceleration wanders. The former drives acceleration with white
noise, the latter drives jerk with white noise. Identical numerical
intensities across the two orders do not imply identical physical noise.

For an interval of length $T$, the noise influence vectors at lag $u$
are $g_2(u)=(u,1)^T$ and $g_3(u)=(u^2/2,u,1)^T$. Integrate the
outer product $q\,g(u)g(u)^T$ from $0$ to $T$:

$$
Q_2=q\begin{bmatrix}T^3/3&T^2/2\\T^2/2&T\end{bmatrix},\qquad
Q_3=q\begin{bmatrix}
T^5/20&T^4/8&T^3/6\\
T^4/8&T^3/3&T^2/2\\
T^3/6&T^2/2&T
\end{bmatrix}.
$$

The deterministic transitions are the familiar polynomial integrations:
$p'=p+vT$ for CV and $p'=p+vT+aT^2/2,\;v'=v+aT$ for CA.
These transitions and covariances give an **exact discrete-time
representation of the continuous SDE** at observation times.

## A genuinely discrete alternative

Draw one zero-mean random acceleration (CV) or jerk (CA) at the start of
each interval and hold it constant until the next draw. Its state
influence is $b=\int_0^T g(u)\,du$, so $Q_{\mathrm{held}}=\sigma^2bb^T$.
This process covariance has rank one for positive noise and duration;
the integrated Wiener covariance is full rank. A discrete random walk
for the highest state alone also needs a convention for what happens
inside the interval: holding an input throughout is one convention,
while applying the entire increment at the endpoint is another.

Match the highest-state increment variance by setting
$\sigma^2=q/T$ for $T>0$. At $T=1,q=1$, the CV models both give
velocity variance $1$, but position variance is $1/3$ for Wiener
forcing and $1/4$ for held acceleration. For CA, position variance is
$1/20$ versus $1/36$. Matching one entry does not match the joint
distribution. The continuous model also composes across subdivisions
of the same interval; independently resampling the held input at the
subdivision changes the physical model.

## Run the comparison

```shell
python3 examples/state-estimation/wiener_lab.py --out /tmp/stage
python3 examples/state-estimation/wiener_lab.py --out /tmp/stage-long --gap 6
python3 -m pytest tests/state-estimation
```

[Position estimates](figures/stage-estimates.svg) ·
[Posterior position uncertainty](figures/stage-uncertainty.svg)

The encoder reads $z=p+\epsilon$ with independent 0.3 m standard
deviation. Each filter propagates mean and covariance, then conditions
on precisely the same reading. The synthetic stage starts coasting,
then accelerates; none of the four filters receives that drive change.
The plots and printed RMSE describe one seeded replay, not a performance
ranking. The position plot connects estimates only at observation times.

1. Compute the four position variances above by hand. Then split one
   second into two half seconds and verify the continuous covariance
   composition. Explain why independently redrawing a held input midway
   does not give the same result.
2. Compare a short and long missing-data gap. Compare the uncertainty
   **before** the next reading in the equations and **after** it on the
   chart; the measurement can pull the posterior uncertainty back down.
3. For a stage with a known motor command and calibrated response, put
   that input into the deterministic mean prediction. Compare that with
   hiding the command and estimating acceleration. Do not treat a
   known command as process noise; reserve noise for what remains unknown.

## Where this goes next

The next part compares [curved drift, known motor inputs, and changing noise](08-dynamics-and-noise.md).

[Särkkä and Svensson, Ch. 4](https://www.cambridge.org/core/books/abs/bayesian-filtering-and-smoothing/discretization-of-continuoustime-dynamic-models/1FEE02E6D4CFE683F48CA64136DECF9D)
gives the linear SDE discretization and separates continuous and
discrete Wiener-velocity constructions.
[Van Loan’s original paper](https://ieeexplore.ieee.org/abstract/document/1101743/)
gives a way to compute the covariance integral beyond these polynomial cases.
