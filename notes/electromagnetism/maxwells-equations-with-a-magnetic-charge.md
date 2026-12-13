# Maxwell’s equations with a magnetic charge

> Type: reference
> Status: current
> Updated: 2026-12-12
> Tags: electromagnetism, maxwell-equations, dimensional-analysis, duality

I had written two versions of Maxwell’s equations next to each other. In one, magnetic field lines have no sources. In the other, I gave them a source and immediately had a units question: **if electric charge comes in coulombs, what would magnetic charge come in?** The answer depends on how you define magnetic charge. The units in the margin tell us which convention I was using.

## 1. Start with ordinary vacuum electromagnetism

In SI, with electric charge density $\rho_e$ and current density $\mathbf J_e$,

$$
\begin{aligned}
\nabla\cdot\mathbf E &= \rho_e/\epsilon_0,
&\qquad \nabla\cdot\mathbf B &= 0,\\
\nabla\times\mathbf E &= -\partial_t\mathbf B,
&\qquad \nabla\times\mathbf B &= \mu_0\mathbf J_e
     +c^{-2}\partial_t\mathbf E.
\end{aligned}
$$

Maxwell’s equations tell us how the sources and fields are related. The Lorentz force tells us what the fields do to a test charge:

$$
\mathbf F=q_e(\mathbf E+\mathbf v\times\mathbf B).
$$

That’s already a units check. Multiplying $\mathbf B$ by a speed makes $\mathbf v\times\mathbf B$ the same kind of quantity as $\mathbf E$: force per coulomb. In vacuum we can also write $\mathbf D=\epsilon_0\mathbf E$ and $\mathbf H=\mathbf B/\mu_0$, so $\nabla\cdot\mathbf D=\rho_e$.

## 2. Make the units do some work

The short unit chain in the notebook was right: $\mathrm C=\mathrm{A\,s}$, $\mathrm{Wb}=\mathrm{V\,s}$, $\mathrm F=\mathrm{C/V}$, and $\mathrm H=\mathrm{Wb/A}$. The last two are the farad and henry; bold $\mathbf H$ is a field, not the unit symbol. These identities follow the [BIPM SI Brochure](https://www.bipm.org/en/si-brochure-9).

| Quantity | Equivalent SI units | In kg, m, s, A |
| --- | --- | --- |
| Electric field $\mathbf E$ | V/m = N/C | kg m s⁻³ A⁻¹ |
| Magnetic flux density $\mathbf B$ | T = Wb/m² = N/(A m) | kg s⁻² A⁻¹ |
| Electric displacement $\mathbf D$ | C/m² | s A m⁻² |
| Magnetic field strength $\mathbf H$ | A/m | A m⁻¹ |
| Vacuum permittivity $\epsilon_0$ | F/m = C/(V m) | kg⁻¹ m⁻³ s⁴ A² |
| Vacuum permeability $\mu_0$ | H/m = Wb/(A m) = N/A² | kg m s⁻² A⁻² |
| Capacitance | F = C/V | kg⁻¹ m⁻² s⁴ A² |
| Inductance | H = Wb/A | kg m² s⁻² A⁻² |

The circuit analogy is useful: capacitance relates charge to voltage, $Q=CV$; inductance relates **flux linkage** to current, $\lambda=LI$, in a linear inductor. Permittivity and permeability are the corresponding *vacuum field ratios* $\mathbf D/\mathbf E$ and $\mathbf B/\mathbf H$ in the sense of scalar proportionality, not the capacitance and inductance of a particular device.

One margin check was Gauss’s law: taking a divergence adds a factor of $1/\mathrm m$, so $[\nabla\cdot\mathbf D]=\mathrm{C/m^3}$. That’s exactly the unit of the source on the right.

The product $\mu_0\epsilon_0$ has units $\mathrm{s^2/m^2}$, as it must: $\mu_0\epsilon_0=c^{-2}$. Their ratio gives a second useful conversion, the [vacuum impedance](https://physics.nist.gov/cuu/pdf/all.pdf) $Z_0=\sqrt{\mu_0/\epsilon_0}=\mu_0c$, about $377\,\Omega$.

## 3. Add the hypothetical source

Keep the exact convention from the notebook: define the magnetic charge $g$ by the total outward $\mathbf B$ flux through a closed surface,

$$
g=\oint \mathbf B\cdot d\mathbf A.
$$

Electric charge is similarly the outward **$\mathbf D$ flux**, while electric **$\mathbf E$ flux** is $q_e/\epsilon_0$. Charge is the signed amount of source enclosed, not the field strength at a point. In the force law it also sets how strongly a particle responds to the field. This definition makes $g$ a quantity in **webers**. The local source has units $\mathrm{Wb/m^3}$ and its current density has units $\mathrm{Wb/(m^2\,s)}=\mathrm{V/m^2}$. The two equations that change are

$$
\nabla\cdot\mathbf B=\rho_m,\qquad
\nabla\times\mathbf E=-\partial_t\mathbf B-\mathbf J_m.
$$

The minus sign ensures $\partial_t\rho_m+\nabla\cdot\mathbf J_m=0$: taking the divergence of a curl gives zero. The electric equations give the same continuity law for electric charge. An ordinary bar magnet still gives zero net outward $\mathbf B$ flux through a closed surface. It is a dipole, not this hypothetical source.

You may see magnetic pole strength measured in **ampere-meters** instead. That convention uses $g/\mu_0$, with $\nabla\cdot\mathbf B=\mu_0$ times the corresponding density. The difference is normalization, not a competing physical prediction.

## 4. Rotate the two columns, not physical space

You can’t add a volt per meter to a tesla. You *can* mix $\mathbf E$ with $c\mathbf B$, and you can mix $q_e$ with $g/Z_0$ because both are in coulombs. Let $\mathbf G=c\mathbf B$, $\rho_*=\rho_m/Z_0$, and $\mathbf J_*=\mathbf J_m/Z_0$. The equations now pair up:

$$
\begin{aligned}
\nabla\cdot\mathbf E &=\rho_e/\epsilon_0,
&\qquad \nabla\cdot\mathbf G&=\rho_*/\epsilon_0,\\
\nabla\times\mathbf E&=-c^{-1}\partial_t\mathbf G-Z_0\mathbf J_*,
&\qquad \nabla\times\mathbf G&=c^{-1}\partial_t\mathbf E+Z_0\mathbf J_e .
\end{aligned}
$$

Apply the same two-dimensional rotation to the field pair and to both source pairs:

$$
(\mathbf E,\mathbf G)\longmapsto
(\mathbf E\cos\theta+\mathbf G\sin\theta,\;
 \mathbf G\cos\theta-\mathbf E\sin\theta).
$$

The equations keep their form. So does the generalized Lorentz force if the test charges rotate too:

$$
\mathbf F=
q_e(\mathbf E+\mathbf v\times\mathbf B)
+\frac{g}{Z_0}\left(c\mathbf B-\frac{\mathbf v\times\mathbf E}{c}\right).
$$

At $\theta=\pi/2$, a positive pure electric charge maps to a **negative** pure magnetic charge in this rotation convention; at $-\pi/2$ it maps to a positive one. We rotated the descriptions of the fields and sources together. We didn't turn an electron into a monopole in the lab.

This is **electric–magnetic duality**, not the usual electromagnetic gauge freedom. A gauge transformation changes the potentials while leaving $\mathbf E$ and $\mathbf B$ unchanged; duality mixes the fields themselves. It’s a continuous classical symmetry of the source-free vacuum equations, or of the extended equations with both source types transformed together. Holding a nonzero electric-only source fixed breaks that symmetry. See [David Tong’s electromagnetism notes](https://www.damtp.cam.ac.uk/user/tong/justem) for gauge transformations and monopoles, and his [discussion of electromagnetic duality](https://www.damtp.cam.ac.uk/user/tong/susy/susy6.pdf#page=54).

That’s what the unit conversions were buying us: **$c$ puts the two fields on the same scale, and $Z_0$ puts the two charges on the same scale.** Only then does the rotation make sense.
