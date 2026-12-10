# 11. A receiver rides a Shuttle-style mission

> Type: reference
> Status: needs-review
> Updated: 2026-12-10
> Tags: state-estimation, process-models, gps, aerospace-history

[Series index](readme.md) · [Process-model derivations](10-three-process-models.md)

Imagine a little GPS receiver riding inside an orbiter. On the pad it
reports roughly the same position every time. After liftoff, successive
fixes move rapidly. Later, in orbit, the vehicle is still moving quickly,
so the question becomes how close the new fix is to the predicted
curved path rather than how far it is from the previous fix. On the way
back, the atmosphere and then the runway change what to expect between
fixes. From the receiver’s
perspective, every available fix still looks like a timestamp and a
position. What changed was the system being observed.

This is a **hypothetical, nominal mission** and a story about estimation.
The fixes are imagined receiver solutions, not raw satellite ranges, flight
telemetry, or a claim of all-phase GPS coverage. The diagram shows the
order of events, not their duration or a trajectory.

~~~mermaid
flowchart LR
  Pad["Pad<br/>stationary reference"]
  Ascent["Powered ascent<br/>known input vs uncertainty"]
  Pad --> Ascent
  Ascent --> Orbit["Orbital coast<br/>curved drift"]
  Orbit --> Deorbit["Deorbit<br/>short commanded event"]
  Deorbit --> Entry["Atmospheric entry<br/>changing environment"]
  Entry --> Glide["Glide and rollout<br/>new physical constraints"]
~~~

| Phase in the story | What changes in the prediction? | Where the series isolates the idea |
| --- | --- | --- |
| Pad | Position is approximately stationary. Scatter in reported positions is not evidence the orbiter is wandering. | [Persistent bias versus readout noise](09-derive-the-noise.md) |
| Powered ascent | The powered vehicle has a commanded input. Separate the part treated as known from the uncertainty that remains. | [Driven lab stage, CWCV and CWCA](10-three-process-models.md#a-driven-stage-constant-commanded-acceleration) |
| Orbital coast | Even while there is no thrust, the expected path is curved. A straight line can diverge without any random force at all. | [Civilian circular-orbit prediction](08-dynamics-and-noise.md#civilian-orbit-nonlinear-drift-even-with-noise-turned-off) |
| Deorbit | A known event changes the predicted motion. It is not the same as evidence that the sensor got noisier. | [Known input versus inferred acceleration](08-dynamics-and-noise.md#motorized-stage-known-drive-versus-inferred-acceleration) |
| Atmospheric entry | The environment varies. A constant process-noise assumption need not represent each part of the story equally well. | [Time-varying versus state-dependent diffusion](08-dynamics-and-noise.md#lab-instrument-noise-that-changes-with-conditions) and [its Itô counterpart](09-derive-the-noise.md#2-derive-one-state-dependent-noise-example-exactly) |
| Glide, touchdown, rollout | Unpowered does not mean constant velocity. Contact with the runway changes the nature of the motion again; a fix alone does not label the transition. | [Drive on versus off in a damped stage](10-three-process-models.md#c-damped-stage-driven-and-unpowered-cases) |

[Open the mission phase and evidence map](figures/shuttle-phase-evidence.svg).

## STS-118: what the historical record establishes

Endeavour gives the story a real setting. The selected milestones below
come from NASA's postflight [STS-118 mission
summary](https://www.nasa.gov/mission/sts-118/) and the [ISS visiting
vehicle chronology](https://www.nasa.gov/international-space-station/space-station-visiting-vehicles/)
under Expedition 15. Dates and times, where shown, are as reported.
These are event markers, not samples from a flight path.

| Date (2007) | Historical milestone | What this establishes |
| --- | --- | --- |
| Aug. 8, 6:36 p.m. EDT | Liftoff from Kennedy Space Center | The start of the flight, not an ascent position series. |
| Aug. 9 | Crew inspected Endeavour's heat shielding in orbit | Orbital activity before docking; not an uninterrupted coast interval. |
| Aug. 10 | Docked with the International Space Station | Beginning of the docked period. Mark this separately from free flight. |
| Aug. 19 | Undocked from the station | Beginning of the free-flight return period, not the start of atmospheric entry. |
| Aug. 21 | Returned to Kennedy after deorbit | The postflight summary establishes the sequence, but this exhibit does not locate an entry boundary in a position series. |
| Aug. 21, 12:32:16–12:33:20 p.m. EDT | Main gear touchdown through wheel stop | Two distinct events about a minute apart, not a sequence of runway position fixes. |

The [NASA entry-navigation technical
report](https://ntrs.nasa.gov/citations/20080014095) identifies STS-118
as the first Shuttle flight with three GPS receivers replacing its three
legacy TACAN units. That is evidence about the configuration and use
during entry, not a public time series of receiver fixes across the
mission. The [broader navigation
overview](https://ntrs.nasa.gov/citations/20100039589) describes multiple
onboard and ground systems, rather than the one receiver in the story.

NASA's [Earth Observations archive](https://eol.jsc.nasa.gov/FAQ/#vector-cycles-used-for-shuttle-missions)
lists STS-118 among the missions with ground-derived orbital history
vectors and describes a typical archive cadence of about 40 vector
samples per day. That is not a verified count for this flight. The
vectors are not onboard GPS observations or a position reference across
every flight phase. This exhibit has not imported them or verified a
launch-to-touchdown reference.

## Two comparisons, two different questions

| Route | What to do at the boundary | What the result can say |
| --- | --- | --- |
| Independently sourced segments | Preserve each segment's source, time basis, and coordinate frame. Reset the estimate and covariance at each join under the same initialization rules for every model. Report the reset and leave any gap unscored. | Model performance within the recorded windows. It says nothing about crossing the joins. |
| One continuous synthetic lab run | Generate one reference and pass every model the same noisy fixes and gaps. Carry the estimate and covariance across the scripted phase changes; do not reset them from truth. | Whether model differences persist through transitions and observation gaps in this controlled experiment. It is not flight performance. |

A date in the timeline is not a reference position. An orbital archive
is not a set of innovations. If an archival segment is added later,
record its coverage, gaps, time basis, coordinate frame, and units
before using it as a reference. Report an innovation only where an
observation arrived. Report a prior position error only where there is
a reference from the same time and frame. The [bench
dashboard](13-innovations-by-phase.md) shows those distinctions on its
own synthetic data.

## Follow-on: what persists from launch to landing?

The [continuous bench replay](16-one-clock-three-regimes.md) runs all three
bench regimes on one clock, with shared fixes and a reset control. It is
an executable comparison for the process-model lesson, not a Shuttle
trajectory replay.

[Chapter 15, Beyond Constant Acceleration](15-what-persists.md), is the
worked follow-on to this case study. Read it after the process-noise
derivation and the consistency lab. Its question applies across the
mission narrative: when the operating conditions change, what should
remain the same in the *model*?

| Mission window | Question to carry into the follow-on | Runnable teaching analogue |
| --- | --- | --- |
| Pad and powered ascent | Which changes belong to a known drive, and which remain unexplained after accounting for it? | [Driven lab stage](10-three-process-models.md#a-driven-stage-constant-commanded-acceleration) |
| Orbital coast | If the expected path curves without a disturbance, would a straight-line baseline just explain away curvature as noise? | [Curved drift with noise turned off](08-dynamics-and-noise.md#civilian-orbit-nonlinear-drift-even-with-noise-turned-off) |
| Atmospheric return | If an effective coefficient persists but the environment changes, why should acceleration and its uncertainty change? | [Changing gain on the test rail](15-what-persists.md#match-once-then-change-the-experiment) |
| Touchdown and rollout | Which comparisons end when contact changes the physical assumptions? | [Carried state versus independent windows](13-innovations-by-phase.md#a-joined-display-is-not-a-continuous-run) |

On the rail, two models agree at one gain. When the gain doubles, the
coefficient model's *added* position variance quadruples while CWCA's
stays flat. That result comes from an exact bench calculation. It
illustrates the modeling question for return; it is not an estimate of
Shuttle uncertainty. The scalar and vector coefficients in Chapter 15
are examples of alternate state choices, not evidence that one set of
states describes the mission from pad to wheel stop.

Keep three pieces of evidence distinct in the write-up: NASA's historical
milestones, the continuous synthetic bench replay, and the standalone
rail calculation. For the replay, compare estimates on the same fixes
and gaps: score prior error and coverage where reference values exist,
and score innovations only where fixes arrive. Use
[Chapter 14](14-four-questions-of-consistency.md) to check residual
structure without bridging missing samples or resets. This draft has no
launch-to-landing reference or flight innovation results.

## What remains the same

For this thought experiment, imagine the same interface at each phase:
time, position in a declared frame, and an uncertainty attached to each
available fix. A missing fix is just a missing observation. It does not
imply a different process model or that the state is frozen. Keep the
process covariance for motion between observations separate from the
uncertainty of the fix itself.

Carrying continuous dynamics between discrete readings is also different
from assuming measurements arrive continuously. Part 9 derives how
an SDE accumulates covariance over a gap; Part 10 lets the reader
change the dynamics while keeping the forcing fixed, and then do the
reverse. The stage and sensor experiments are runnable; this mission
vignette does not supply onboard flight models, mission parameters,
guidance logic, or an operational navigation replay.
