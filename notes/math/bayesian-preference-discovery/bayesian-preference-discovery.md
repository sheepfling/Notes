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

## Learning a preference prior from one choice

Suppose we know the menu and the chosen option, but not the chooser's
unit taste vector $w$. Start with deterministic linear utility and assume
the menu itself tells us nothing about taste, as with an assigned menu.
The chosen option $a$ then identifies the region $C_a$ of vectors that
prefer it to **every** available alternative. It does not tell us how
the rejected options rank against one another. With a fixed prior, we
just restrict it to $C_a$ and renormalize.

To learn about the **prior itself**, give the group's taste distribution
a parameter $\theta$: draw $\theta$ once, then draw each person's taste
independently from $p(w\mid\theta)$ conditional on $\theta$. For a single
observed choice, the likelihood of $\theta$ is the mass its taste
distribution puts in the winning region:

$$
P(a\mid M,\theta)=\int_{C_a}p(w\mid\theta)\,dw,\qquad
p(\theta\mid M,a)\propto P(a\mid M,\theta)\,p(\theta).
$$

Here $M$ is the observed menu, and the integral is over taste directions.
For a first approximation, put weights on a small grid of unit vectors
and sum the weights of the vectors for which $a$ wins. Assign ties
consistently before doing the sum.

For the menu above, suppose two candidate group priors give the lottery's
winning region masses of $0.60$ and $0.20$. Under equal prior odds, observing
one person choose the lottery shifts the odds to $3:1$. For a **different**
person drawn from the same group and offered the same menu, the predicted
chance of choosing the lottery moves from $0.40$ to
$0.75(0.60)+0.25(0.20)=0.50$.

A single choice distinguishes priors only through the mass they assign
to its winning region. Priors with equal mass there keep their previous
odds, even if they put that mass on very different taste vectors.

## One choice updates an unknown taste distribution

Let the unit taste vector be $(b,d)$, with $b,d\ge0$, and give an
option with benefit $x$ and an unpleasant feature $z$ utility $bx-dz$.
Between $A=(2,1)$ and $B=(1,0)$, choosing $B$ reveals that $d\ge b$
(if ties go to $B$). Call this region $C$. The choice reveals a
tradeoff, not the exact strength of the aversion.

Let $H$ be a base distribution over taste directions, and let $q$ be
the unknown fraction of the population in $C$. Use the prior

$$
q\sim\operatorname{Beta}(cH(C),c[1-H(C)]),\qquad c>0,
$$

assuming $0<H(C)<1$. The concentration $c$ controls how strongly the
prior is centered on $H(C)$. An independently sampled person's choice
of $B$ has likelihood $q$, so the posterior adds one to the first Beta
parameter. For $H(C)=1/4$ and $c=4$, this is
$\operatorname{Beta}(1,3)\to\operatorname{Beta}(2,3)$.
The prediction for a new person on this menu goes from **25% to 40%**.
No individual taste weight was observed.

The same result extends across menus. Put a
[Dirichlet-process prior](https://doi.org/10.1214/aos/1176342360) with
base $H$ and concentration $c$ on the population distribution. On a grid
of unit directions this is just a Dirichlet prior on their unknown
frequencies, with parameters $c$ times the base probabilities. Given the
first person's exact direction $w_1$, the next-person predictive
distribution is $(cH+\delta_{w_1})/(c+1)$. But the observed choice
only puts $w_1$ in $C$, so average over $w_1\sim H(\cdot\mid C)$:

$$
P(w_2\in D\mid w_1\in C)=
\frac{cH(D)+H(D\mid C)}{c+1}.
$$

Here $D$ can be the winning region of an option in a **different** menu.
If choices are noisy, replace $H(\cdot\mid C)$ with $H$ reweighted by the
observed choice's likelihood. This is a one-observation result, not a
rule for adding fractional counts as if all subsequent tastes were known.

Notice that two base priors can agree on the chooser's posterior and
disagree on how surprising the choice was. In the lottery example,
uniform directions on the first quadrant or on the whole circle give
the same conditional arc. But they assign the choice about **44.7%**
and **11.2%** probability, respectively, a Bayes factor of **4** in favor
of the quadrant prior.

With $b>0$, offering extra benefit $\Delta x$ at extra discomfort
$\Delta z>0$ tests $d/b$ against $\Delta x/\Delta z$. Repeating one
menu estimates a single tail probability. Varying that ratio across
menus lets us estimate the population distribution at multiple thresholds.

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
