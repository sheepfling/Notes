# 9. From the SDE to the covariance the filter uses

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, applied-math, reproducibility

[Series index](readme.md) · [Wiener motion models](07-wiener-motion-models.md) ·
[Changing diffusion](08-dynamics-and-noise.md)

A covariance matrix labeled “process noise” is not a model specification.
To reconstruct it, identify what is uncertain, where it enters, whether
it persists, and how it is integrated over time.

## 1. Derive the discrete covariance

For a linear state with a known input, write the Itô model as
$dx=(Ax+Bu)\,dt+G\,dW$, with unit independent Wiener increments. For a
time-invariant $A$, multiply by the integrating factor $e^{-At}$ and
integrate across an interval of length $T$:

$$
x(t+T)=e^{AT}x(t)+\int_0^T e^{A(T-s)}Bu(t+s)\,ds
       +\int_0^T e^{A(T-s)}G\,dW_{t+s}.
$$

The last integral has mean zero and, by Itô isometry, covariance

$$
Q_d(T)=\int_0^T e^{A\tau}GG^\mathsf{T}e^{A^\mathsf{T}\tau}\,d\tau.
$$

Consequently $P^-=e^{AT}P^+e^{A^\mathsf{T}T}+Q_d(T)$ when the new
noise is independent of the starting state. A known input moves the mean;
it does not add covariance by itself. With non-unit driving increments
of intensity $Q_c$, replace $GG^\mathsf{T}$ by $GQ_cG^\mathsf{T}$.

Check the result by splitting the interval. The earlier noise propagates
through the later transition before the later noise is added:

$$
Q_d(a+b)=e^{Ab}Q_d(a)e^{A^\mathsf{T}b}+Q_d(b).
$$

For CWCV, the last column of $e^{A\tau}$ is $(\tau,1)^T$; squaring
its position entry and integrating yields $qT^3/3$. With CWCA that
entry is $\tau^2/2$, yielding $qT^5/20$. This derives the leading
diagonal entries of the matrices in Part 7 without memorizing them.

## 2. Derive one state-dependent noise example exactly

Let a positive synthetic laboratory signal satisfy
$dX=\sigma X\,dW$ with deterministic starting value $X(0)=x_0$.
There is no drift in $X$. Itô’s rule for $X^2$ gives

$$
d(X^2)=2\sigma X^2\,dW+\sigma^2 X^2\,dt.
$$

The stochastic integral has zero mean, so $E[X]=x_0$ and
$dE[X^2]/dt=\sigma^2E[X^2]$. Therefore

$$
\operatorname{Var}[X(t)]=x_0^2\left(e^{\sigma^2 t}-1\right).
$$

Freezing the diffusion coefficient at the mean instead gives
$x_0^2\sigma^2t$. It matches only to first order in $\sigma^2t$:
$E[X^2]=(E[X])^2+\operatorname{Var}[X]$, so the mean alone loses a
term. This is an Itô moment calculation, not a claim that the state
is Gaussian. In fact the exact solution from applying Itô’s rule to
$\log X$ is $X=x_0\exp(\sigma W_t-\sigma^2t/2)$.

[See the exact and frozen diffusion curves](figures/state-dependent-diffusion.svg).

## 3. Decide where the uncertainty belongs

| Quantity | Model it as | Consequence |
| --- | --- | --- |
| Known commanded input | Deterministic term | Changes the predicted mean. |
| Unmodeled fast fluctuations | Process disturbance, with a stated intensity or time correlation | Changes the predicted state covariance. |
| Unknown constant gain or bias | Persistent uncertain parameter or a state with stated dynamics | Errors stay correlated across readings. |
| Independent readout noise | Measurement covariance $R$ | Adds uncertainty to a reading, not to the latent dynamics. |
| Systematic mismatch between prediction and data | Model discrepancy to diagnose | Inflating $Q_d$ alone does not explain or remove bias. |

As a calibration example, take one unknown offset $b$ per thermometer
trial and one independent readout error $\epsilon_i$ per reading.
The error in the average is $b+\frac1N\sum_i\epsilon_i$. Its variance
is $\sigma_b^2+\sigma_r^2/N$, not $(\sigma_b^2+\sigma_r^2)/N$.
With $N=2000$, $\sigma_b=0.25$ °C, and $\sigma_r=0.12$ °C, the
standard deviations are about **0.2500 °C** and **0.0062 °C**,
respectively. The latter assumes the offset is redrawn for every reading.

[See the calibration floor](figures/calibration-floor.svg).

## Exercises and references

1. Derive the CWCV position–velocity covariance by integrating
   $q\tau$; then derive the CWCA position–acceleration term.
2. Double $\sigma$ in the diffusion example and compare early-time
   and late-time error from freezing the coefficient. The variance
   exponent depends on $\sigma^2$, not $\sigma$.
3. Increase the thermometer sample count by 100 times. Explain why
   that cannot identify the unknown bias in a single trial. What
   would change if you added one independent calibrated reference?

~~~shell
python3 examples/state-estimation/noise_lab.py --out /tmp/noise-lab --sigma 0.55
python3 -m pytest tests/state-estimation
~~~

The covariance integral is developed in [Särkkä and Svensson, Ch. 4](https://www.cambridge.org/core/books/abs/bayesian-filtering-and-smoothing/discretization-of-continuoustime-dynamic-models/1FEE02E6D4CFE683F48CA64136DECF9D)
and [Van Loan’s original matrix-exponential paper](https://ieeexplore.ieee.org/abstract/document/1101743/).
For Itô’s rule and moment calculations, see
[Särkkä and Solin, *Applied Stochastic Differential Equations*](https://users.aalto.fi/~ssarkka/pub/sde_book.pdf).
For repeatability versus longer-term variability in measurement, see
the [NIST measurement-process handbook](https://www.itl.nist.gov/div898/handbook/mpc/section2/mpc21.htm).
