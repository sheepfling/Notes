# 8. Curved drift, known inputs, and changing noise

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, applied-math, reproducibility

[Series index](readme.md) · [Wiener motion models](07-wiener-motion-models.md)

Three short experiments answer different questions. In each, separate
the deterministic prediction, the process covariance, and the
measurement covariance before choosing a filter.

## Civilian orbit: nonlinear drift even with noise turned off

Use an ideal civilian satellite in an inertial frame with central gravity.
In nondimensional units take gravitational parameter and circular radius
both equal to one. The dynamics are $\dot r=v$ and
$\dot v=-r/\|r\|^3$. Starting at $(1,0)$ with velocity $(0,1)$, the
position is $(\cos t,\sin t)$. Differentiate twice to check it by hand.
The constant-velocity prediction is $(1,t)$. Their leading position
difference is radial and scales as $t^2/2$ for small $t$, even with
zero process noise. Increasing covariance does not fix the mean.

[See the tangent error](figures/orbit-drift.svg). To extend this into
an orbit-filter exercise, first check a numerical propagator against
the analytic circle; then add synthetic position observations and
compare a linearized update with a sigma-point realization. Keep
integration error separate from model discrepancy. The current
exercise compares deterministic predictions only. See [NASA’s orbit
primer](https://science.nasa.gov/wp-content/uploads/2023/05/GDC_OrbitPrimer.pdf).

## Motorized stage: known drive versus inferred acceleration

Over an interval of length $T$ with known acceleration $u$, its
contribution is $(uT^2/2,uT)$ in the position-velocity prediction.
The alternative estimates acceleration as a hidden state from encoder
readings. The plot runs both on the same noisy readings, with a two-second
gap following a motor start. At the end of the gap, the known command
alone adds 2 m to its predicted position, before seeing the new reading.

[Compare the two estimates](figures/known-input.svg). Start with perfect
motor calibration, then change the command supplied to the filter but
leave the synthetic truth alone. Watch for a persistent residual rather
than interpreting command mismatch as more encoder noise.

## Lab instrument: noise that changes with conditions

Take a sensor-offset state with no deterministic drift. Let a recorded,
dimensionless lab stimulus $\ell(t)=1+t$ (with $t$ measured in seconds)
scale its diffusion. In baseline units, if $\ell$ multiplies the
coefficient of $dW$, the variance rate is $\ell^2$. If $\ell$ multiplies
the **variance rate**, the coefficient of $dW$ is $\sqrt{\ell}$.
The models give accumulated variances $T+T^2+T^3/3$ and $T+T^2/2$,
respectively. Freezing either rate at the starting value gives $T$.
At $T=2$, these predict $26/3$, $4$, and $2$.

[See the three variance curves](figures/diffusion-scaling.svg).
Here the stimulus is known. A state-dependent diffusion is a different
problem because evaluating the coefficient at the estimated mean need
not give its expected squared value. Likewise, measurement noise that
depends on operating conditions belongs in the observation model, not
in the SDE. For the SDE and moment framework, see [Särkkä and Solin,
*Applied Stochastic Differential Equations*](https://users.aalto.fi/~ssarkka/pub/sde_book.pdf).

Run all three figures from the repository root:

    python3 examples/state-estimation/dynamics_lab.py --out /tmp/dynamics-lab
