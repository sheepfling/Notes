# Six Dots, One Triangle

> Type: reference
> Status: current
> Updated: 2026-12-13
> Tags: graph-theory, ramsey-theory, games, puzzles

Draw six dots and grab two differently colored pencils. Take turns connecting any two dots that aren't already connected. The first person to make a triangle in their own color wins. Crossing lines don't create new dots: a triangle must use three of the original six.

That’s the rule in my notebook. In [Gustavus Simmons’s *Sim*](https://boardgamegeek.com/boardgame/33153/game-sim), the same move **loses** instead. Either way, the game can't end in a draw on six dots. The reason has nothing to do with play style or who goes first.

**[Play the HTML version](six-dots-one-triangle.html).** Download the file from GitHub and open it in a browser; GitHub's code view doesn't run it. Two people share the board. You can switch between five and six dots or flip the win condition. No internet connection is needed to play.

## Pick a dot and count its edges

Imagine that all fifteen edges have been colored, without worrying about which player moved when. Pick any dot, $P$. Five edges join it to the other dots. At least three of those edges must be the same color: if each color had at most two edges, there could only be four.

Call that color red and pick three red neighbors, $A,B,C$. Now forget the other two dots. Just inspect the three edges among $A,B,C$.

![Two cases of the six-dot proof. A red edge between two of three red neighbors closes a red triangle with P; without a red edge, those neighbors form a blue triangle.](six-dot-proof.svg)

If one of those three edges is red, say $AB$, then $PAB$ is a red triangle. If none is red, all three are blue and $ABC$ is a blue triangle. In either case, a triangle must have appeared by the time the last edge was claimed. That's the no-draw proof. It doesn't tell us which player can force a win.

## Now take one dot away

On five dots, color the rim of the pentagon red and all five diagonals blue. The blue edges form a pentagram, but as a graph it is still a five-cycle. The red rim is another five-cycle. Neither has a triangle, and together they use every edge.

![Five dots with a solid red pentagon and dashed blue pentagram. The crossing points are not vertices.](five-dot-draw.svg)

This isn't just a static coloring. Take turns drawing an unused rim edge in red and an unused star edge in blue. Since the final coloring has no triangle, none of the earlier positions can have had one. That's a real draw under either rule.

Put the two boards together and you get the classic result **$R(3,3)=6$**: six is the smallest number of vertices for which every red-blue coloring of the complete graph has a monochromatic triangle. The five-dot drawing shows why the number can't be smaller; the pigeonhole argument shows why it can't be larger.

## Check the two boards

With Node.js installed, run `node --test tests/graph-theory/test_six_dots.cjs` from the repository root. The checks use the playable HTML's actual rule functions. They examine all $2^{10}$ five-dot and $2^{15}$ six-dot colorings, verify both winner conventions, and replay a legal five-dot draw.
