# Newton's Method Beyond the Square Jacobian

> Type: reference
> Status: current
> Updated: 2026-12-12
> Tags: numerical-methods, newton-method, pseudoinverse

*From tangent lines and square roots to minimum-norm corrections on implicit curves.*

Newton's method is usually introduced as a way to find a root of a scalar function. But what happens when we have one equation and several unknowns? The same geometric idea survives, provided we replace the ordinary inverse of a derivative with an appropriate pseudoinverse of the Jacobian.

## 1. Newton's method as a tangent-line construction

Suppose we want to solve $f(x)=0$. At a current estimate $c$, the tangent line is

$$
t(x;c)=f(c)+f'(c)(x-c).
$$

Equivalently, its slope is $m=f'(c)$ and its intercept is $b=f(c)-cf'(c)$. If $r$ is the root of the tangent line, then

$$
0=t(r;c)=f(c)+f'(c)(r-c).
$$

Provided $f'(c)\ne 0$, this gives the signed correction $c-r=f(c)/f'(c)$. Using the tangent's root as our next estimate yields

$$
\boxed{x_{n+1}=x_n-\frac{f(x_n)}{f'(x_n)}}.
$$

The line perpendicular to the tangent through $(c,f(c))$ is

$$
p(x;c)=f(c)-\frac{x-c}{f'(c)}.
$$

A more general vector representation uses the normal direction $(-f'(c),1)^T$, which also works when the tangent is horizontal. This normal direction will reappear when we consider an implicitly defined curve.

## 2. A familiar example: square roots

To compute $\sqrt{a}$ for $a>0$, solve $f(x)=x^2-a=0$. Since $f'(x)=2x$,

$$
\begin{aligned}
x_{n+1}
&=x_n-\frac{x_n^2-a}{2x_n}\\
&=\frac{x_n^2+a}{2x_n}\\
&=\frac{1}{2}\left(x_n+\frac{a}{x_n}\right).
\end{aligned}
$$

Starting with $x_0>0$ selects the positive root. This is the familiar Babylonian square-root iteration. Conversely, solving $\sqrt{x}-a=0$ for $a>0$ finds $x=a^2$; it is not the same square-root computation.

## 3. What if the Jacobian is not square?

Consider the implicit equation

$$
F(\mathbf z)=y^2-x=0,
\qquad
\mathbf z=\begin{bmatrix}x\\y\end{bmatrix}.
$$

Instead of an isolated root, we now have a whole curve, $x=y^2$. Its Jacobian is

$$
J(\mathbf z)=\begin{bmatrix}-1&2y\end{bmatrix}.
$$

The Newton construction asks for a correction $\delta\mathbf z$ such that the linearized residual vanishes:

$$
F(\mathbf z)+J(\mathbf z)\,\delta\mathbf z=0.
$$

This is one linear equation in two unknowns. There are infinitely many corrections, and the usual inverse of $J$ does not exist. One natural choice is the correction with the smallest Euclidean norm:

$$
\delta\mathbf z
=\underset{J\mathbf d=-F}{\operatorname{argmin}}\;\|\mathbf d\|_2
=-J^+F,
$$

where $J^+$ is the Moore–Penrose pseudoinverse.

For a real matrix $A$, the following two full-rank formulas are useful:

$$
A^+=
\begin{cases}
(A^TA)^{-1}A^T,&\text{full column rank},\\
A^T(AA^T)^{-1},&\text{full row rank}.
\end{cases}
$$

Full row rank makes the linearized equation solvable for any residual. For a tall full-column-rank matrix, the pseudoinverse instead gives the least-squares correction when the equation is inconsistent. These formulas explain the algebra; a QR or SVD-based solve avoids explicitly forming the normal equations in numerical code.

Here, $J$ has full row rank, but not full column rank. In fact,

$$
J^TJ=\begin{bmatrix}1&-2y\\-2y&4y^2\end{bmatrix},
\qquad
\det(J^TJ)=0.
$$

On the other hand, $JJ^T=1+4y^2>0$, so

$$
J^+=J^T(JJ^T)^{-1}
=\frac{1}{1+4y^2}\begin{bmatrix}-1\\2y\end{bmatrix}.
$$

The generalized Newton iteration is therefore

$$
\boxed{
\begin{bmatrix}x_{n+1}\\y_{n+1}\end{bmatrix}
=
\begin{bmatrix}x_n\\y_n\end{bmatrix}
-\frac{y_n^2-x_n}{1+4y_n^2}
\begin{bmatrix}-1\\2y_n\end{bmatrix}
}.
$$

In components,

$$
\begin{aligned}
x_{n+1}&=x_n+\frac{y_n^2-x_n}{1+4y_n^2},\\
y_{n+1}&=y_n-\frac{2y_n(y_n^2-x_n)}{1+4y_n^2}.
\end{aligned}
$$

These steps move along the gradient $\nabla F=(-1,2y)^T$, normal to the local level set. Each step is an orthogonal projection onto the *linearized* zero set, not necessarily onto the original nonlinear curve. The iteration does not generally compute the globally closest point on that curve.

An interesting consequence follows directly from the quadratic form of $F$. Writing $e_n=y_n^2-x_n$, expansion of the next residual gives

$$
\begin{aligned}
e_{n+1}
&=e_n-\delta x_n+2y_n\delta y_n+(\delta y_n)^2\\
&=(\delta y_n)^2\\
&=\frac{4y_n^2}{(1+4y_n^2)^2}e_n^2.
\end{aligned}
$$

The linear part cancels exactly: the remaining error is second order in the previous residual. This explains the local quadratic reduction of the residual without implying a unique solution on the curve.

## 4. Fixing a coordinate changes the problem

Suppose our goal is actually to find $\sqrt{a}$. We must keep $x=a$ fixed; allowing both coordinates to move solves a different problem.

One tempting approach is to compute the two-dimensional correction above and discard its $x$ component. This produces

$$
y_{n+1}
=y_n-\frac{2y_n(y_n^2-a)}{1+4y_n^2}
=\frac{2y_n^3+(1+2a)y_n}{1+4y_n^2}.
$$

Although this is a legitimate iteration, it is not Newton's method on the fixed-$x$ problem. It is equivalent to damping the ordinary scalar Newton step by the factor $4y_n^2/(1+4y_n^2)$ when $y_n\ne0$. In particular, it stalls at $y=0$ even when $a>0$.

The proper way to enforce the constraint is to fix $x=a$ *before* forming the Newton correction. Now the residual is $g(y)=y^2-a$, and the reduced Jacobian is simply $g'(y)=2y$. We recover

$$
\boxed{y_{n+1}=\frac{1}{2}\left(y_n+\frac{a}{y_n}\right)},\qquad y_n\ne0.
$$

For example, start at $(x,y)=(4,1)$. The unrestricted pseudoinverse step moves to $(3.4,2.2)$. The masked step that holds $x$ fixed moves to $(4,2.2)$. The correctly constrained Newton step moves to $(4,2.5)$, heading toward $(4,2)$.

All three constructions use local derivative information, but they solve different linearized problems. The choice of which variables are free is part of the mathematics, not an implementation detail.

## Conclusion

The scalar Newton step finds the zero of a tangent line. The pseudoinverse Newton step finds the closest zero of a linearized residual in the space of free variables. Both are instances of the same construction:

$$
F(\mathbf z)+J(\mathbf z)\,\delta\mathbf z\approx 0.
$$

For underdetermined systems, the pseudoinverse chooses a minimum-norm correction. If a coordinate must remain fixed, that restriction belongs in the linearized problem itself. In other words, the inverse answers how to move; the formulation determines what problem the movement solves.
