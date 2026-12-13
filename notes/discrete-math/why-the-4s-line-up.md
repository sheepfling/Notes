# Why the 4s Line Up

> Type: reference
> Status: current
> Updated: 2026-12-12
> Tags: binary, hamming-distance, puzzles

I found two versions of this grid in an old notebook: a half-filled triangle and a fully colored square. The giveaway was the line of 4s. Why do they run from corner to corner?

![A 16 by 16 grid of four-bit Hamming distances. The main diagonal contains zeroes and the opposite diagonal contains fours.](four-bit-hamming-grid.svg)

## Count the flips

Write each number from 0 to 15 with exactly four bits. The **Hamming distance** between two numbers is the count of positions where they disagree. For example, `0011` (3) and `0100` (4) differ in their last three bits.

XOR puts a 1 at every disagreement. In Python, the whole calculation is `(a ^ b).bit_count()`.

## Read the diagonals

- **Zeroes:** each number agrees with itself in all four places.
- **Fours:** each number has exactly one partner that disagrees everywhere. Flip all four bits and you get $15-a$. For example, `0111` (7) becomes `1000` (8). So the 4s sit at $a+b=15$.
- **Mirror:** swapping row and column leaves the distance unchanged. That's why the first notebook page only needed a triangle.

Flip only one number and every match becomes a mismatch, and vice versa. So the distance changes from $d$ to $4-d$. Flip both numbers and the distance stays the same.

## Every row has the same color counts

Starting at any number, there are four ways to flip exactly one bit and six ways to flip exactly two. In general, choosing $k$ positions to flip gives $\binom{4}{k}$ numbers at distance $k$. That’s **1, 4, 6, 4, 1** in every row.

Try this before looking at the grid: **What’s the distance from 5 to 10?** They add to 15, so all four bits differ.

## The cube hiding in the notebook

The other notebook pages go one step further: they draw arrows from 0 to 7, 11, 13, and 14. These are precisely the four numbers with three 1s. The rule is to **join two numbers if exactly three bits differ**.

![Sixteen nodes and 32 edges for the graph of three-bit moves, layered by the shortest number of moves from zero. The path 0, 7, 9, 2, 15 is highlighted.](three-bit-cube.svg)

Now relabel every number with an odd count of 1s by flipping all four of its bits. Leave the even ones alone. A three-bit move always changes parity, so exactly one end of every edge gets flipped. Three disagreements become one. The relabeling is its own inverse, so it gives exactly the ordinary four-dimensional cube: the same graph as connecting labels that differ in one bit.

The grid tells you how far apart any two labels are in bits. The graph asks a different question: how many three-bit moves does it take to get there? From 0 to 7 takes **one move**, even though the Hamming distance is **three**.

## Where permutations come in

How many shortest routes go from `0000` to `1111`? Under the cube relabeling, neither endpoint changes. Each one-bit position must be flipped exactly once on a shortest route. There are four choices for the first flip, three for the second, two for the third, and one for the last: **$4!=24$ shortest routes**. In the notebook’s three-bit labels, you’re choosing which bit to *leave alone* at each step, using each of the four choices once. Same 24 orders, different labels.
