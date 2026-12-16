# Li and Jilkov on motion models for tracking

> Type: reference
> Status: current
> Updated: 2026-12-16
> Tags: estimation, tracking, orbit-determination, reading-notes

**The question is what to predict between observations, not which
observation belongs to which track.** Motion assumptions that are useful
in one physical regime can be misleading in another. The survey organizes
its models around that distinction rather than presenting one universal
model.

X. Rong Li and Vesselin P. Jilkov, [*Survey of Maneuvering Target
Tracking. Part II: Motion Models of Ballistic and Space
Targets*](https://doi.org/10.1109/TAES.2010.5417150), *IEEE Transactions
on Aerospace and Electronic Systems*, 46(1), 96–119, January 2010.

## What the authors survey

The journal abstract identifies three regimes: powered flight, coast, and
atmospheric reentry. It explicitly sets aside uncertainty about which
object generated a measurement. The authors' [earlier conference
version](https://citeseerx.ist.psu.edu/document?doi=0bba28b3f0c6bf64714e2d4943b8cf5b71e3dce7&repid=rep1&type=pdf)
makes the structure of the argument clearer:

| Part of the discussion | Plain-language reading |
| --- | --- |
| Physical and coordinate preliminaries | Before comparing models, agree on the frame and on which physical effects the model includes. Values describing the same motion need not look the same in an Earth-fixed and an inertial frame. |
| Coast | When active forcing is absent and atmospheric effects are negligible, the environment explains much of the motion. Gravity is still acting; coast does not mean constant velocity. |
| Atmosphere-dominated motion | Air introduces forces that a gravity-only description misses. The modeling question is what to describe explicitly and what to treat as uncertain. |
| Powered motion | An active input can dominate the state evolution. When the input is unknown, predicting it is a different problem from predicting motion under known environmental forces. |
| Synthesis | Physical structure and stochastic uncertainty are complementary. A physical model provides a nominal prediction; a stochastic model represents what that prediction leaves unexplained. |

The table follows the conference version's topics, not a claimed
page-by-page reading of the journal edition. The journal abstract and
citation are verified; the journal full text was not accessible. The
conference version says its main emphasis is ballistic missile tracking,
though it notes that some motion models also apply to satellites. This
note describes the comparison at a conceptual level, not weapon-specific
model equations or implementation.

## What “constant” means in an estimator

The important distinction is **constant in the nominal prediction** versus
**known and physically constant**. An unknown coefficient can be held
fixed in the deterministic part of a model while uncertainty in that
coefficient grows between observations. A later measurement can also
change the estimate of a parameter modeled as strictly constant. Those
are different mechanisms: uncertainty about the estimate does not prove
the underlying parameter changed.

Likewise, a scalar coefficient only controls one modeled degree of
freedom. A vector can describe directional effects, but whether the
measurements can distinguish those components is a separate question.
A more expressive state does not, by itself, supply more information.

## Civilian example: a low-Earth-orbit science satellite

For NASA's [CYGNSS mission](https://science.nasa.gov/blogs/notes-from-the-field/2015/08/10/deploying-cygnss/),
the same satellite can be predicted with or without atmospheric drag in
the model. The two descriptions answer the same question under different
assumptions: where do we expect it to be at the next observation? Drag
matters in low Earth orbit; a gravity-only prediction is a baseline,
not a promise of accuracy. This is an illustration of the survey's
modeling distinction, not a claim that the authors evaluated CYGNSS.

Three questions stay separate:

1. **Motion:** given the present state, what future states are plausible?
2. **Measurement:** given one of those states, what would the instrument
   report?
3. **Association:** which object, if any, generated the report?

[NASA's account of spacecraft navigation](https://science.nasa.gov/learn/basics-of-space-flight/chapter13-1/)
gives a civilian counterpart to the first two questions. The survey
deliberately leaves the third out. Its value is as a map of modeling
assumptions, not as evidence that one tracker or model wins on every
dataset.
