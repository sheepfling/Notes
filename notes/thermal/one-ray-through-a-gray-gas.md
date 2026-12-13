# Single-ray radiative transfer in a gray gas

> Type: reference
> Status: current
> Updated: 2026-12-13
> Tags: radiative-transfer, gray-gas, numerical-integration

The layer update is invariant to subdivision when the source radiance is constant. If the source varies, refining the layers approximates the continuous transfer integral.

![A ray travels from the far boundary through three gas layers toward the observer. Optical depth is measured in the opposite direction, from the observer-facing boundary into the gas.](one-ray-gray-gas.svg)

## Constant-source layer update

Use an idealized gray gas in local thermal equilibrium, with absorption
and emission but no scattering. Let $I$ be frequency-integrated radiance,
in $\mathrm{W\,m^{-2}\,sr^{-1}}$. If $\kappa$ is the gray absorption
coefficient, a ray segment has optical thickness
$\Delta\tau=\int \kappa\,ds$, measured along the ray. A slice at constant
temperature $T$ has source radiance $B(T)=\sigma T^4/\pi$.

The slice transmits the fraction $t=e^{-\Delta\tau}$ of the incoming
radiance. It also emits $B(1-t)$ toward us. Together they give

$$
I_{\rm out}=tI_{\rm in}+(1-t)B.
$$

That is the constant-source layer solution of the
[non-scattering transfer equation](https://wegcwww.uni-graz.at/publ/users/gki/web/arsclisys/publications/publ2001/EW-IGAMWissBer-No11-174p-y2001.pdf#page=27).
Start at the far boundary and apply this update from back to front.
Every contribution is attenuated by all the gas between its slice and
the observer. Radiance is already directional; we're not integrating
it over viewing angles or converting it to watts.

## Invariance under subdivision

Split a constant-$B$ layer into two pieces with transmissions $t_1$
and $t_2$, numbered in the order the ray encounters them. Composing the
updates gives

$$
I_{\rm out}
=t_2[t_1 I_{\rm in}+(1-t_1)B]+(1-t_2)B
=t_1t_2 I_{\rm in}+(1-t_1t_2)B.
$$

The product of the transmissions is the transmission of the original
layer, since optical thicknesses add. This works for any partition,
even unequal slices. The key factor is $1-e^{-\Delta\tau}$: for thin
slices it's approximately $\Delta\tau$. A slice that gets thinner must
emit less. Adding a fixed $B$ for every added slice would be adding
fictitious emission.

## Spatially varying source

Measure $\tau$ from the observer-facing boundary into the gas. For
total ray optical depth $\tau_\ast$ and incident radiance $I_{\rm bg}$
at the far boundary, the continuum answer is

$$
I_{\rm obs}= I_{\rm bg}e^{-\tau_\ast}
+\int_0^{\tau_\ast}B(\tau)e^{-\tau}\,d\tau.
$$

For a piecewise continuous source, freezing $B$ at a representative
point in each slice and integrating its attenuation exactly converges
to this integral as the largest slice thickness tends to zero.

For a check with a known answer, use $I_{\rm bg}=0$, $\tau_\ast=1$, and
$B(\tau)=B_0(1+\tau)$. The exact answer is
$I_{\rm obs}/B_0=2-3/e\approx 0.89636168$. Sampling $B$ at slice midpoints
gives:

| Equal optical-depth slices | $I_{\rm obs}/B_0$ |
| ---: | ---: |
| 1 | 0.94818084 |
| 2 | 0.90947631 |
| 4 | 0.89965055 |
| 8 | 0.89718454 |
| 16 | 0.89656743 |
| 32 | 0.89641312 |

For a uniform layer, a change under subdivision beyond roundoff indicates an error in the update. For a varying source, compare the refined result with the transfer integral.
