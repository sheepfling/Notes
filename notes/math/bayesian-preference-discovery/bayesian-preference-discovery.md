# Bayesian preference discovery from choice

> Type: reference
> Status: current
> Updated: 2026-12-16
> Tags: bayesian-inference, decision-theory, game-theory

A person chooses between a known option and a lottery. The choice tells us
something about their preferences before we see what the lottery returns.

## The menu is part of the observation

Let $w$ be a latent preference vector, $h$ the decision context, and
$\pi_w(a\mid h)$ the probability that type $w$ chooses action $a$. Then

$$
p(w\mid h,a)=
\frac{\pi_w(a\mid h)\,p(w\mid h)}
{\int \pi_v(a\mid h)\,p(v\mid h)\,dv}.
$$

If the actor has private beliefs about the lottery or its consequences, put
those beliefs in the latent type too. The likelihood uses the actor's menu,
information, and decision rule. A forced choice has likelihood one for
every type and therefore tells us nothing about taste.

For a tractable case, suppose utility is $w^\mathsf{T}x$ and each action
induces a fixed lottery with mean feature vector $z_a$. The best action
maximizes $w^\mathsf{T}z_a$. Seeing action $a$ restricts the posterior to

$$
w^\mathsf{T}(z_a-z_b)\ge 0\qquad\text{for each available }b,
$$

with ties handled by the choice rule. One choice cuts out a *region* of
preference space. If choices are noisy, a [conditional logit
likelihood](https://escholarship.org/uc/item/0p99072q) can soften the
boundary instead of discarding all types outside it.

## One choice changes the next prediction

The menu contains sure outcomes at $0^\circ$ and $90^\circ$, plus a
lottery that returns $30^\circ$ or $60^\circ$ with equal probability.
All outcomes are unit vectors. Put a uniform prior on the taste angle
$\phi\in[0^\circ,90^\circ]$.

The two sure options are worth $\cos\phi$ and $\sin\phi$. The lottery
is worth $m(\cos\phi+\sin\phi)$, where $m=(1+\sqrt 3)/4$. It beats
both sure options exactly when

$$
2\sqrt 3-3\le \tan\phi\le \frac{1}{2\sqrt 3-3}.
$$

Seeing the lottery chosen leaves a uniform posterior on
$[24.896^\circ,65.104^\circ]$. Now change the menu: offer sure outcomes
at $0^\circ$ and $60^\circ$. The $0^\circ$ option wins below
$30^\circ$. Its predicted choice probability drops from $30/90$,
or **33.3%**, to about **12.7%**. No exact taste vector was recovered.

![The prior spans zero to ninety degrees. The lottery choice narrows it to about twenty-five to sixty-five degrees, reducing the probability of a taste below thirty degrees.](preference-posterior.svg)

## Dirty Santa: taking something versus opening something

The open gifts are visible, but only legal steals belong in the menu. Opening
is a lottery over the wrapped gifts. If the original multiset is public and
the wrapping assignment is hidden and uniform, the revealed gifts can be
subtracted to compute that lottery. Otherwise the observer needs a prior.
Choosing to open is evidence about preferences; what comes out of the
wrapping is a separate observation.

For the full game, give each action its expected **final** utility. A visible
gift may be taken back later, while a gift burnt by this steal is secured.
That explains why declining a visible gift need not indicate dislike. The
player may prefer the lottery, expect to lose the visible gift, or know
something about what is wrapped. Separating those explanations requires
different menus, better observations, or stronger assumptions.

The next player inherits both a new board and a new posterior. If players'
preferences share a group-level prior, an observed choice can also update
predictions for players who have not moved. With independent tastes and
known priors, it tells us directly about the actor, not about everyone else.

## Verification

The check independently enumerates the preferred action over a dense angular
grid and compares the posterior interval and next-choice probability with
the closed form. From the repository root, with pytest installed:

~~~sh
python -m pytest -q tests/math/test_bayesian_preference_discovery.py
~~~
