# Zeros, Brackets, and the Rules Between

> Type: reference
> Status: current
> Updated: 2026-12-12
> Tags: abstract-algebra, associators, commutators, median-algebras

The [first note](https://github.com/sheepfling/Notes/pull/30) sorted structures by the properties they promise. On the next notebook spread I started pulling those promises apart. Does an identity work on both sides? Can I move the parentheses if one input repeats? And is a rule about three variables the same as a three-input operation?

## 1. Identity, zero, inverse: which side?

Let $ab$ be a binary product on a nonempty set. In the first four rows, $a$ varies over the whole set. In the last two, $a$ is fixed.

| Property | Law | What to notice |
| --- | --- | --- |
| Left identity $e_L$ | $e_La=a$ | The left element leaves the other alone |
| Right identity $e_R$ | $ae_R=a$ | The right element leaves the other alone |
| Left zero $z_L$ | $z_La=z_L$ | The left element absorbs the other |
| Right zero $z_R$ | $az_R=z_R$ | The right element absorbs the other |
| Left inverse $l$ of $a$ | $la=e$ | Refers to a chosen two-sided identity |
| Right inverse $r$ of $a$ | $ar=e$ | Refers to the same identity |

If both kinds of identity exist, $e_Le_R$ equals both $e_L$ and $e_R$. The same argument for $z_Lz_R$ gives one two-sided zero. Neither argument uses associativity. For inverses, the familiar proof *does* use it: $l=l(ar)=(la)r=r$. This proves that the left and right inverses coincide when both exist in a monoid. It does not turn a lone left inverse into a right inverse. On the nonnegative integers, the maps $s(n)=n+1$ and $p(n)=\max(n-1,0)$ obey $p\circ s=\mathrm{id}$ but not $s\circ p=\mathrm{id}$.

The notebook’s **left zero** and **right zero** rows describe entire semigroups. A **left-zero semigroup** has $ab=a$ for every pair. On a set with more than one element, every element is a left zero *and* a right identity, but there is no right zero or left identity. In a **right-zero semigroup**, $ab=b$, and all those roles reverse. Both products are associative and idempotent; neither is commutative on a set with more than one element.

### Cancellation versus division

Left cancellation, $ab=ac\Rightarrow b=c$, says that a fixed row of the operation table has no repeats. Right cancellation does the same for columns. These are uniqueness statements; division also requires **existence**. On a finite set a one-to-one translation is onto, so both cancellations are equivalent to quasigroup division. On an infinite set the distinction matters: addition on the nonnegative integers cancels, but $3+x=2$ has no solution there.

An identity alone doesn't give division. Division alone doesn't give an identity either: subtraction modulo three has unique solutions on both sides, with $0$ a right identity but no left identity.

## 2. Swapping inputs versus moving parentheses

When the algebra has subtraction, define the **commutator** and **associator** by

$$
[a,b]=ab-ba,\qquad (a,b,c)=(ab)c-a(bc).
$$

The commutator vanishes when a pair commutes. The associator vanishes on triples for which the parentheses can move. Matrix multiplication distinguishes them: it is associative, but $[E_{12},E_{21}]=\operatorname{diag}(1,-1)$ for the elementary $2\times2$ matrices. In a group a common commutator is $aba^{-1}b^{-1}$, which equals the identity exactly when $a$ and $b$ commute. Neither formula belongs to a bare magma: one needs subtraction; the other needs inverses as well as the group product.

For the first four rows below, if subtraction is unavailable read “vanishes” as “the two products are equal.”

| Law | What it permits |
| --- | --- |
| Left alternative | $(a,a,b)=0$ |
| Right alternative | $(a,b,b)=0$ |
| Flexible | $(a,b,a)=0$ |
| Associative | $(a,b,c)=0$ for all triples |
| Power-associative | Every product of copies of a single $a$ is independent of bracketing |
| Idempotent | $aa=a$ for each element |

Associativity implies both alternative laws, flexibility, and power associativity. Separately, idempotence implies power associativity, because every binary subtree made of $a$ collapses to $a$. Commutativity implies flexibility, since $(ab)a=a(ab)=a(ba)$. It need not imply associativity or either alternative law.

In a **bilinear algebra**, left and right alternativity together imply flexibility. The associator is trilinear, so expanding $(a+b,a+b,a)=0$ by left alternativity leaves $(a,b,a)+(b,a,a)=0$; right alternativity kills the second term. This proof uses addition and bilinearity. It isn't a proof about arbitrary operation tables. The octonions are alternative but not associative; see [Baez’s treatment of the associator](https://math.ucr.edu/home/baez/octonions/node2.html).

### Agreeing on three copies is not enough

Take this two-element operation:

| $*$ | 0 | 1 |
| --- | --- | --- |
| **0** | 1 | 0 |
| **1** | 0 | 0 |

It is commutative and flexible. Three copies of any one element agree under either bracketing. But $(00)(00)=0$ while $((00)0)0=1$. Power associativity requires all bracketings at every length.

## 3. Arity is different from the number of variables in a law

| Inputs an operation takes | Examples |
| --- | --- |
| Zero (nullary) | A named identity, the zero vector, the unit of a unital ring |
| One (unary) | Group inverse, vector negation |
| Two (binary) | Multiplication, addition, scalar multiplication |
| Three (ternary) | Associator, median, heap operation |

Scalar multiplication has two inputs of different sorts: a scalar and a vector. The associator is ternary even when built from binary multiplication and subtraction. The **medial law**, $(ab)(cd)=(ac)(bd)$, mentions four variables but uses only a binary operation. Associative commutative products are medial, but the reverse fails: $a*b=(a+b)/2$ on the rationals is medial since both sides average all four inputs. Yet $(0*0)*4=2$ and $0*(0*4)=1$. It also fails both alternative laws: the same triple fails left alternativity, while $(4*0)*0=1$ and $4*(0*0)=2$ fail right alternativity. See the [LOOPS property reference](https://cs.du.edu/~petr/loops/doc/chap7_mj.html).

## 4. Two ternary operations with jobs of their own

**Median.** On a line, $m(a,b,c)$ returns the middle value; on bits it is majority vote. A median algebra abstracts this with symmetry, the majority law $m(a,a,b)=a$, and a compatibility identity such as

$$
m(a,b,m(c,d,e))=m(m(a,b,c),m(a,b,d),e).
$$

The majority rule alone is not the full definition. The operation also defines being *between*: $x$ belongs to the interval from $a$ to $b$ when $m(a,b,x)=x$. See [Bowditch’s median algebra definitions](https://wrap.warwick.ac.uk/id/eprint/79498/7/WRAP_embed-median.pdf#page=3).

**Heap.** Starting with a group, define $h(a,b,c)=ab^{-1}c$. Then $h(a,b,b)=a$, $h(b,b,a)=a$, and

$$
h(h(a,b,c),d,e)=h(a,b,h(c,d,e)).
$$

On a number line this is $a-b+c$: the displacement from $b$ to $c$, applied to $a$. Unlike ordinary addition, it works directly with points without choosing an origin. Choose a point $o$ and $h(a,o,b)$ gives addition relative to that choice. See [heaps and their group construction](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/FE2295741DED4B7E93F2CE9A63639E12/S2050509425101096a.pdf/heaps_of_modules_categorical_aspects.pdf#page=4).

## 5. Let the smallest tables argue back

The companion script enumerates every labeled binary operation on one, two, or three elements: $1+2^4+3^9=19{,}700$ tables. It classifies 19 properties, then saves the first witness it finds for each ordered pair “has property A but lacks property B.” The catalog contains **309 witnessed non-implications**.

For instance, it found a power-associative operation that is not flexible:

| $*$ | 0 | 1 | 2 |
| --- | --- | --- | --- |
| **0** | 0 | 0 | 0 |
| **1** | 0 | 0 | 0 |
| **2** | 0 | 2 | 2 |

The elements $0$ and $2$ are idempotent. The submagma generated by $1$ is $\{0,1\}$, where every product is $0$. So all one-element-generated submagmas are associative. But $(2*1)*2=2$, whereas $2*(1*2)=0$.

From the repository root, run `python3 notes/abstract-algebra/algebra-laws/scan_magma_laws.py` to regenerate `finite-counterexamples.json`; it uses only the standard library and writes the JSON to your current working directory. With pytest installed, run `python3 -m pytest tests/abstract-algebra/test_magma_laws.py` to check the catalog and the worked examples. A witness proves an implication fails. **Not finding one through order three does not prove the implication holds.** The fun part is seeing which questions a two- or three-element table can already settle.
