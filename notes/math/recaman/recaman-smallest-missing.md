# Recamán’s sequence and the smallest missing integer

> Type: reference
> Status: current
> Updated: 2026-12-13
> Tags: sequences, combinatorics

Let $S_n=\{a_0,\dots,a_n\}$ be the set of visited integers. With $a_0=0$, the rule is

$$
a_n =
\begin{cases}
a_{n-1}-n, & a_{n-1}-n\ge 0 \text{ and } a_{n-1}-n\notin S_{n-1},\\
a_{n-1}+n, & \text{otherwise}.
\end{cases}
$$

The first terms are $0,1,3,6,2,7,13,20,12,21,11,\dots$. Adding can revisit a value: $a_{20}=42$, and $a_{24}=18+24=42$ because $18-24<0$.

## Jump arcs

Each jump is a semicircle with diameter $|a_n-a_{n-1}|=n$. Additions go above the number line and subtractions below it. The highlighted paths $62\to42$ at step 20 and $18\to42$ at step 24 meet at the first repeated value.

![Semicircles show the first 24 jumps. Step 20 lands at 42 from the right; step 24 lands at 42 from the left.](recaman-arcs.svg)

[Interactive jump slider](recaman-jump-slider.html): scrub from step 0 to 24 or play the arcs in order. Open the downloaded HTML in a browser.

## The staircase

Define $m(n)=\min(\mathbb Z_{\ge0}\setminus S_n)$. Because $S_n$ only grows, $m(n)$ never decreases. It changes only when $a_n=m(n-1)$. The next missing integer may be much larger because the values between the old and new ones were already visited.

![Log-log step plot of the smallest missing integer. It sits at 19 from step 131 to just before step 99,734 and reaches 1,355 at step one million.](recaman-staircase.svg)

| Step $n$ | New value of $m(n)$ |
| ---: | ---: |
| 0 | 1 |
| 1 | 2 |
| 4 | 4 |
| 131 | 19 |
| 99,734 | 61 |
| 181,653 | 879 |
| 328,002 | 1,355 |

These are all six changes after initialization through one million steps; the plot omits step zero because the horizontal axis is logarithmic. At step 99,734 the sequence finally visits 19. The staircase jumps to 61 because 20 through 60 are already present. At one million steps, 736,749 distinct values have appeared, but 1,355 is still missing.

## What would fill a late hole?

For a target $m$ still unvisited before step $n>m$, adding $n$ cannot reach it. A first hit then occurs exactly when $a_{n-1}=n+m$: subtraction lands on $m$ and the rule must accept it. This suggests inspecting the backward candidate $a_{n-1}-n$ near long-lived holes.

Whether every nonnegative integer appears remains open. Benjamin Chaffin [reports](https://benchaffin.com/recaman/recaman.html) that 852,655 remained the smallest missing integer after a compressed computation beyond $10^{612}$ terms. That is a finite observation, not a proof that 852,655 never appears. See also [OEIS A005132](https://oeis.org/A005132).

## Reproduce

From the repository root, with Python 3.10+, Matplotlib, and pytest:

```sh
python notes/math/recaman/plot_recaman.py
python notes/math/recaman/plot_arcs.py
python -m pytest tests/math/test_recaman.py
```

The scripts recompute the figures and write SVG and PNG copies beside the note.
The HTML runs by itself after downloading; GitHub’s file view shows its source.
