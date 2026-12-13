# The Algebra of Algebraic Structures

> Type: reference
> Status: current
> Updated: 2026-12-12
> Tags: abstract-algebra, groups, quasigroups, lattices

My notebook had a table of names on the left and properties across the top. What does a monoid have that a semigroup doesn't promise? What makes a loop different from a group? Then the table started to look like an algebra of its own. You could combine two rows and ask what new row you get.

On the second page I drew an arrow from “associative quasigroup” to “group,” labeling it “identity.” The surprise is that the arrow collapses: **ask for associativity and division, and an identity comes for free.**

## Four questions to ask about one operation

Start with a nonempty set and a binary operation $*$ that always returns an element of that set. That's a **magma**. Everything else in the table adds a promise:

- **A, associativity:** $(a*b)*c=a*(b*c)$.
- **I, identity:** One element $e$ satisfies $e*a=a*e=a$ for every $a$.
- **D, division:** For any $a,b$, each of $a*x=b$ and $y*a=b$ has a unique solution. On a finite multiplication table, this says each symbol appears exactly once per row and column.
- **C, commutativity:** $a*b=b*a$.

The notebook labeled the third column “inverse/division.” **Division** is the better word here. An individual inverse would normally be defined using an identity, which a quasigroup needn't have. For example, $a*b=a-b$ modulo $3$ allows both kinds of division, but $0$ is only a right identity and no element is a left identity. See the [LOOPS mathematical background](https://cs.du.edu/~petr/loops/doc/manual.pdf#page=8) for quasigroups, loops, and their multiplication tables.

| Required, besides closure | Usual name | With commutativity also required |
| --- | --- | --- |
| Nothing | Magma | Commutative magma |
| A | Semigroup | Commutative semigroup |
| I | Unital magma | Commutative unital magma |
| D | Quasigroup | Commutative quasigroup |
| A, I | Monoid | Commutative monoid |
| I, D | Loop | Commutative loop |
| A, I, D | Group | Abelian group |

A property omitted from a row is **not required**, not forbidden. Every group is also a monoid, just as every square is a rectangle.

![Seven-node lattice of required properties before adding commutativity. From magma, the three first steps are associativity, identity, and division. Monoid and loop lead to group.](algebra-property-lattice.svg)

## Why associative division forces an identity

Choose any $a$. Unique solvability of the equation $a*e=a$ gives an $e$. For every $x$,

$$
a*(e*x)=(a*e)*x=a*x.
$$

Uniqueness for equations of the form $a*u=b$ lets us cancel the initial $a$, giving $e*x=x$. For the other side, write any $x$ as $y*a$, using division on the other side. Then

$$
x*e=(y*a)*e=y*(a*e)=y*a=x.
$$

So $e$ works on both sides. Division now supplies left and right inverses, and associativity makes them equal: if $l*a=e$ and $a*r=e$, then $l=l*(a*r)=(l*a)*r=r$. An associative quasigroup is a group. If it was also commutative, it is an abelian group.

## The algebra hiding in the table

Order the rows by how much they **require**. To combine two sets of requirements, take their union and add anything forced by it. This is the **join**. The **meet** keeps only the requirements common to both. Together they make a **lattice**.

Take **semigroup** and **quasigroup**. Their shared requirements are just those of a magma. Their combined requirements are A and D, but that forces I, so their join is **group**. The raw union isn't the final answer; you have to close it under implication.

Four switches would give $2^4=16$ exact yes/no patterns. The two patterns where A and D are true but I is false cannot happen, one for each setting of C. The other **14** do occur. The pytest cases verify an explicit finite multiplication table for each one. From the repository root, run `python -m pytest tests/abstract-algebra/test_structure_lattice.py` with pytest installed. The seven-node diagram shows the lattice before requiring commutativity; there is a second copy with C required, where each commutative structure also satisfies the corresponding weaker requirements. A commutative monoid is still a monoid.

There's even a difference from ordinary set algebra. In this lattice,

$$
I\wedge(A\vee D)=I,\qquad
(I\wedge A)\vee(I\wedge D)=\varnothing.
$$

So it isn't distributive. That's what I like about the original table: after giving names to operations, we'd found a new operation on the names, and it had its own rules.
