# Square area from five equal-area rectangles

> Type: reference
> Status: current
> Updated: 2026-12-13
> Tags: geometry, area, puzzles

A square is tiled by five rectangles, all with the same area. One blue rectangle runs down the entire right edge. An orange rectangle fills the top of the remaining space and is **2 units tall**. Below it are three rectangles: yellow on the left, and green stacked above red on the right.

![Five equal-area rectangles tile a square. The orange strip at the upper left is 2 units tall.](five-equal-rectangles-one-square.svg)


## Derivation

Let $A$ be the area of one rectangle and $w$ the width of the orange rectangle. Then the orange strip has area $A=2w$.

Now look at the **whole block below the orange strip**. Yellow, green, and red fit together to make a single rectangle. It has the same width $w$, but its area is $3A$. Its height is therefore

$$
\frac{3A}{w}=\frac{3(2w)}{w}=6.
$$

The side of the square is $2+6=8$, so its area is

$$
\boxed{8^2=64\text{ square units}}.
$$

## Check the dimensions

Each piece must have area $64/5=12.8$. The blue strip is 8 units tall, so it’s $12.8/8=1.6$ units wide. That leaves $8-1.6=6.4$ units for the orange strip, whose area is indeed $6.4\times2=12.8$.

For orange-strip height $h$, the lower block has height $3h$ and the square has side $4h$.

A published version of the same puzzle appears in [Five Rectangles in a Square](https://www.puzzleprime.com/lessons/five-rectangles-in-a-square/).
