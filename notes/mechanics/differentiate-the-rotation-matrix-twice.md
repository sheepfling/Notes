# Differentiate the rotation matrix twice

> Type: reference
> Status: current
> Updated: 2026-12-12
> Tags: mechanics, rotation-matrices, coriolis, reference-frames

A bead slides along a spinning rod. At one instant it's moving outward
at a constant rate, and the rod is spinning steadily. The bead can
still be accelerating both inward and sideways. The easiest way I
found to see why was to write one matrix equation and differentiate
it twice.

## Pick a direction for the matrix

Let $R(t)$ map column vectors from the **rotating frame to the inertial
frame**, with a shared, fixed origin. If $\mathbf q(t)$ is the
bead's position in rotating coordinates, its inertial position is
$\mathbf x=R\mathbf q$.

Write $\Omega=[\boldsymbol\omega_b]_\times$, where
$\boldsymbol\omega_b$ is angular velocity **in rotating coordinates**
and $[\mathbf w]_\times\mathbf v=\mathbf w\times\mathbf v$.
Then $\dot R=R\Omega$. If instead you use inertial components
$\boldsymbol\omega_s=R\boldsymbol\omega_b$, the same derivative is
$\dot R=[\boldsymbol\omega_s]_\times R$. Both versions were in my
notebook. The order changes because the coordinates of $\boldsymbol\omega$
change. You can also check that $R^\mathsf{T}\dot R$ is skew-symmetric
by differentiating $R^\mathsf{T}R=I$.

## Where the two comes from

Differentiate $\mathbf x=R\mathbf q$:

$$
\dot{\mathbf x}=\dot R\,\mathbf q+R\dot{\mathbf q}.
$$

Differentiate again. Each term contributes one copy of
$\dot R\dot{\mathbf q}$. Using $\ddot R=R(\dot\Omega+\Omega^2)$ gives

$$
\boxed{
R^\mathsf{T}\ddot{\mathbf x}=
\ddot{\mathbf q}
+2\Omega\dot{\mathbf q}
+\dot\Omega\,\mathbf q
+\Omega^2\mathbf q .
}
$$

These are, in order, the relative, Coriolis, Euler, and centripetal
terms of the **inertial acceleration**, expressed in the rotating basis.
If you're solving for the relative acceleration instead, move the
three rotation terms to the other side. That flips their signs; in
particular, the centripetal term becomes the outward centrifugal term
in the rotating-frame equation of motion. If the pivot is translating
as well, add its inertial acceleration to the forward result.
See also [MIT's rotating-axes treatment](https://ocw.mit.edu/courses/16-07-dynamics-fall-2009/befffaf20475c1a379c3ac52e91a78cb_MIT16_07F09_Lec21.pdf#page=3).

## Put the bead on a rod

For a planar rod, write $\mathbf q=(s,0,0)^\mathsf{T}$, where $s$ is
the distance along the rod. Let $\omega=\dot\theta$ and
$\alpha=\ddot\theta$ be positive counterclockwise. In the rod's radial
and tangential directions, the result reads

$$
a_r=\ddot s-s\omega^2,\qquad
a_\theta=2\omega\dot s+s\alpha.
$$

![Snapshot of a bead on a rod pointing right. At steady spin with outward sliding, centripetal acceleration points toward the pivot and Coriolis acceleration points forward, perpendicular to the rod.](rotating-rod-acceleration.svg)

At one instant take $s=2\,\mathrm m$, $\dot s=0.5\,\mathrm{m/s}$,
$\omega=2\,\mathrm{rad/s}$, and $\ddot s=\alpha=0$. The inertial
acceleration has an inward component of $8\,\mathrm{m/s^2}$ and a
forward tangential component of $2\,\mathrm{m/s^2}$. Stop the bead
from sliding and the forward term disappears; the inward one remains.

That factor of two isn't something to memorize separately. It appears
once when a rotating frame turns the bead's sliding velocity, and once
when the bead's changing radius changes its rotational velocity.
