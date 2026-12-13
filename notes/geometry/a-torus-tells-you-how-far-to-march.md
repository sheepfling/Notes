# A torus tells you how far to march

> Type: reference
> Status: current
> Updated: 2026-12-12
> Tags: geometry, signed-distance, sphere-tracing

In an old notebook I had a ring, a few circles, and a derivative
that ended up looking like the normal of a sphere. The torus has a
good way to catch that mistake: **on the inner rim, the outward normal
points into the hole.**

![Cross-section through the torus axis, with two circular tube sections and arrows pointing out of the right-hand tube at both its inner and outer rims.](torus-section-and-normals.svg)

## First find the center ring

Take a ring torus around the $z$ axis. Its center ring has radius $R$
and its tube radius is $r$, with $0<r<R$. At a point $(x,y,z)$, write

$$
\rho=\sqrt{x^2+y^2},\qquad q=\rho-R,\qquad D=\sqrt{q^2+z^2}.
$$

Here $D$ is the Euclidean distance to the center ring. When $\rho>0$,
the closest point on the ring shares the same azimuth as $(x,y,z)$.
In that meridional slice, the problem reduces to distance from the
center of a circle of radius $r$. The signed distance is therefore

$$
d(x,y,z)=D-r.
$$

It’s negative inside the tube, zero on the surface, and positive
outside. There's a **plus** between $q^2$ and $z^2$: they're squared
lengths of perpendicular legs.

## Keep the radial offset in the derivative

For $\rho>0$, the chain rule gives $\nabla\rho=(x/\rho,y/\rho,0)$.
Differentiate $D$ using $q=\rho-R$:

$$
\nabla d=
\frac{1}{D}
\left(q\frac{x}{\rho},\ q\frac{y}{\rho},\ z\right).
$$

At the outer rim $(R+r,0,0)$ this gives $(1,0,0)$. At the inner rim
$(R-r,0,0)$ it gives $(-1,0,0)$. The sign of $q$ does the work. This
gradient has unit length where defined. On the symmetry axis
($\rho=0$) and on the center ring ($D=0$), the distance still exists,
but this gradient does not: there isn't a unique nearest surface
point there. Neither singularity is on the surface of this ring torus.

## March along the ray, not along the gradient

Take a ray $\mathbf p(t)=\mathbf o+t\mathbf v$, with $\|\mathbf v\|=1$,
starting outside. If the current distance is $d(\mathbf p)>0$, the
open ball of that radius around $\mathbf p$ contains no surface.
Advance by that radius **along the ray**:

$$
t_{\rm next}=t+d(\mathbf p(t)).
$$

Stop when the distance is at or below a small positive tolerance, or
report a miss if the ray passes the search interval. If an iteration
budget runs out first, treat it as unresolved. This is [sphere tracing](https://graphics.stanford.edu/courses/cs348b-20-spring-content/uploads/hart.pdf).
The safe-step argument needs a true distance or a conservative lower bound;
an arbitrary implicit function with the same zero set can overshoot.

For example, let $R=2$, $r=0.5$, and start at $(3.4,0,0.35)$ heading
in the $-x$ direction. The first intersection is at
$x=2+\sqrt{0.5^2-0.35^2}\approx2.357071$. The steps approach it from
outside:

| Step | $x$ | Distance |
| ---: | ---: | ---: |
| 0 | 3.400000 | 0.943087 |
| 1 | 2.456913 | 0.075560 |
| 2 | 2.381353 | 0.017620 |
| 3 | 2.363733 | 0.004779 |

The distance chooses the **step size**. The ray chooses the **step
direction**. Once you hit the torus, the gradient gives the **normal**.
