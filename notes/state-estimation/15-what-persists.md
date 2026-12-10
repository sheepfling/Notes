# 15. Beyond constant acceleration: what persists?

> Type: tutorial
> Status: needs-review
> Updated: 2026-12-10
> Tags: state-estimation, process-models, applied-math

A process model is a hypothesis about what persists through time. In a
constant-velocity model, it is velocity. In a constant-acceleration model,
it is acceleration. But sometimes acceleration is what you get after a
persistent parameter passes through a changing physical relationship. If you
put the random walk on that parameter, the prediction and its uncertainty
can change even when the parameter has no nominal drift.

[Part 9](09-derive-the-noise.md) derived the covariance of a few familiar
disturbances. [Part 14](14-four-questions-of-consistency.md) showed how to
diagnose a prediction once you have run a filter. Here we go back one step:
which quantity should get the disturbance in the first place?

This is also the worked follow-on to the
[Shuttle launch-to-landing study](11-a-receiver-on-a-shuttle.md#follow-on-what-persists-from-launch-to-landing).
The case study provides the sequence of questions, from a known drive
through curved coast to a changing environment and ground contact. The
test rail below isolates one of them without using flight telemetry or
trying to reproduce the Shuttle's navigation.

## Three hypotheses on a lab bench

Picture a cart on a straight test rail. At each test setting, a measured,
programmed gain multiplies a dimensionless calibration coefficient. The
gain has units of acceleration per unit coefficient. Treat it as known and
constant within one prediction interval. Compare the three hypotheses:

| Hypothesis | State | Nominal motion | Direct disturbance |
| --- | --- | --- | --- |
| CWCV | Position, velocity | Holds velocity | Velocity increment |
| CWCA | Position, velocity, acceleration | Holds acceleration | Acceleration increment |
| Coefficient random walk | Position, velocity, coefficient | Holds the coefficient | Coefficient increment |

CWCA and the coefficient model each have three states. At any one fixed,
nonzero gain they can be reparameterizations of each other. The difference
is what they carry across a change in gain. Suppose the gain is initially
$1\;\mathrm{m/s^2}$ per unit coefficient, and the nominal coefficient is
$1$. Both models predict $1\;\mathrm{m/s^2}$ of acceleration. Double the
gain. A held acceleration still predicts $1\;\mathrm{m/s^2}$; a held
coefficient now predicts $2\;\mathrm{m/s^2}$. Neither model needs a random
kick for those two predictions to diverge.

## Derive the noise from what receives it

Let the bench state be $(p,v,c)$, with position $p$, velocity $v$, and
coefficient $c$. For known fixed gain $g$, write

$$
dp=v\,dt,\qquad dv=g c\,dt,\qquad dc=\sqrt{q_c}\,dW.
$$

Here $q_c$ is coefficient variance per second, $W$ is a standard Wiener
process, and there are no independent position or velocity disturbances
in this example. The diffusion column is $(0,0,\sqrt{q_c})^T$. A unit
increment injected into $c$ with $s$ seconds remaining first changes
acceleration by $g$, then velocity by $gs$, and finally position by
$gs^2/2$. Its effect on the terminal state is

$$
h(s)=\begin{bmatrix}gs^2/2\\gs\\1\end{bmatrix}.
$$

Increments on disjoint time intervals are independent. Sum their covariance
contributions and take the continuous limit:

$$
Q(\Delta)=q_c\int_0^\Delta h(s)h(s)^T\,ds
=q_c\begin{bmatrix}
g^2\Delta^5/20 & g^2\Delta^4/8 & g\Delta^3/6\\
g^2\Delta^4/8 & g^2\Delta^3/3 & g\Delta^2/2\\
g\Delta^3/6    & g\Delta^2/2 & \Delta
\end{bmatrix}.
$$

This is the **added** covariance for one interval. Starting uncertainty
must also be propagated: $P^- = F P^+ F^T + Q$, where
$F(p,v,c)^T=(p+v\Delta+gc\Delta^2/2,\,v+gc\Delta,\,c)^T$.
For CWCA, the position entry is $q_a\Delta^5/20$, with $q_a$ in
acceleration-squared per second. For CWCV, the velocity disturbance has
only one integration before it reaches position. That entry is
$q_v\Delta^3/3$, with $q_v$ in velocity-squared per second. The powers
of time come from the route the uncertainty takes through the model.

Changing $g$ changes $Q$ without changing $q_c$. If the gain varies within
the interval, $gs$ and $gs^2/2$ are no longer the right response. A kick
at time $u$ instead reaches velocity through $\int_u^T g(t)\,dt$ and
position through $\int_u^T (T-t)g(t)\,dt$. The same covariance integral
applies with those two responses. In particular, averaging the gain and
then squaring it generally gives a different answer.

## Match once, then change the experiment

Use $\Delta=1$ second, set $q_c=1\;\mathrm{s^{-1}}$, and choose
$q_a$ so the two position variances agree at $g=1\;\mathrm{m/s^2}$.
Hold both intensities fixed as the gain changes.

| Gain (m/s² per unit coefficient) | CWCA position variance (m²) | Coefficient model position variance (m²) |
| --- | --- | --- |
| 0 | 0.0500 | 0 |
| 0.5 | 0.0500 | 0.0125 |
| 1 | 0.0500 | 0.0500 |
| 2 | 0.0500 | 0.2000 |

![Added position variance stays flat for CWCA and rises quadratically with gain for the coefficient model.](figures/same-state-different-noise.svg)

This is an exact benchmark for the stated model, not measured cart data.
The zero-gain result does not say a stationary sensor has perfect
accuracy. The coefficient is still diffusing, but the position this
interval cannot see that uncertainty. Carry its covariance forward: if
the gain comes back, even the previously accumulated coefficient
uncertainty can enter the position prediction. A separate disturbance
channel may also be appropriate if the real cart still gets bumped at
zero gain. That channel needs its own units and evidence.

## Can the measurements tell you the coefficient?

For a noiseless, deterministic test, measure position at $0,T,2T$ while
holding the gain fixed. Taking a second difference cancels the unknown
initial position and velocity:

$$
p(2T)-2p(T)+p(0)=gcT^2.
$$

A coefficient can affect the state prediction and still be hard to infer.
At zero gain, these measurements contain no information about it. At
small gain, dividing by $gT^2$ amplifies measurement noise. If the three
position errors are independent with variance $R$, the second-difference
estimator has variance $6R/(g^2T^4)$, even before accounting for process
noise. This is a different variance from the process-only entry in the
figure. It answers a different question.

## Where the physical examples fit

The same distinction gives a useful vocabulary for the three proposed
model names in the companion manuscript:

- **Gravity-driven motion (GDM):** put the known force field in the drift.
  Residual acceleration disturbances can be represented by a velocity
  diffusion. The six-state layout alone does not make it CWCV.
- **Constant scalar aerodynamic coefficient (CSAC):** carry one effective
  scalar coefficient in the state rather than carrying its acceleration
  as a constant. Density or speed can vary while that coefficient stays
  fixed. The supplied reference also allows direct velocity diffusion.
- **Constant vector aerodynamic coefficients (CVAC):** carry multiple
  effective coefficients. Their effect depends on the local basis as well
  as on the physical scale. State the axes, handedness, and direction of
  the transform before comparing numerical results.

These are descriptive names, not an established taxonomy. In particular,
an effective parameter that incorporates geometry and mass is not the
same quantity as a dimensionless drag coefficient. The bench coefficient
above is dimensionless by construction. The companion manuscript keeps
its physical-model units separate. Its atmospheric profiles, defaults,
and model comparisons should not be treated as calibrated by this lab.

For nonlinear drift, the familiar continuous covariance equation
$\dot P=A P+P A^T+GG^T$ is a local approximation when linearized along the
nominal state with additive diffusion. Integrating that equation instead
of freezing a single large step can change the numerical error; it does
not make the nonlinear Gaussian approximation exact. Likewise, EKF, UKF,
and CKF choose different ways to propagate moments. None decides for you
whether the uncertain variable should be acceleration or a coefficient.

## Reproduce and extend

From the Notes root, with Python 3.10 or newer:

~~~shell
python3 examples/state-estimation/persistence_lab.py --out /tmp/persistence
python3 -m pytest -q tests/state-estimation/test_persistence_lab.py
~~~

The first command writes the SVG and its CSV. Before reading simulated
innovations, try these checks:

1. Double the interval. How much does the added position variance grow
   for the coefficient model? How does that compare with CWCV?
2. Reverse the sign of the gain for a whole interval. Position variance
   stays the same; which cross-covariances change sign?
3. Imagine two independent trials of a gain change using the same noisy
   observation schedule for both models within each trial. What would a
   run of same-sign innovations tell you that mean NIS alone would miss?
   Use [Part 14](14-four-questions-of-consistency.md) to separate
   innovation magnitude, whiteness, prior coverage, and truth error.

**Checks:** Doubling the interval multiplies the respective variances by
32 and 8. Reversing the gain flips the position-to-coefficient and
velocity-to-coefficient terms; the position-to-velocity term keeps its
sign. Same-sign runs can suggest a persistent prediction error, but they
do not identify its cause. Try a correctly specified synthetic baseline
before attributing the pattern to a physical parameter.

Further reading: Särkkä and Solin,
[*Applied Stochastic Differential Equations*, Chapter 6][sde], for the
linear SDE covariance integral, and [Part 7](07-wiener-motion-models.md)
for continuous Wiener inputs versus held per-step disturbances.

[sde]: https://users.aalto.fi/~ssarkka/pub/sde_book.pdf#page=85
