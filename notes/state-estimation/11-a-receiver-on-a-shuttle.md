# 11. A receiver rides a Shuttle-style mission

> Type: reference
> Status: needs-review
> Updated: 2026-12-09
> Tags: state-estimation, process-models, gps, aerospace-history

[Series index](readme.md) · [Process-model derivations](10-three-process-models.md)

Imagine a little GPS receiver riding inside an orbiter. On the pad it
reports roughly the same position every time. After liftoff, successive
fixes move rapidly. Later, in orbit, the vehicle is still moving quickly,
so the question becomes how close the new fix is to the predicted
curved path rather than how far it is from the previous fix. On the way back, the atmosphere and
then the runway change what to expect between fixes. From the receiver’s
perspective, every available fix still looks like a timestamp and a
position. What changed was the system being observed.

This is a **hypothetical, nominal mission** and a story about estimation.
The fixes are imagined receiver solutions, not raw satellite ranges, flight
telemetry, or a claim of all-phase GPS coverage. The diagram shows the
order of events, not their duration or a trajectory.

~~~mermaid
flowchart LR
  Pad["Pad<br/>stationary reference"] --> Ascent["Powered ascent<br/>known input vs uncertainty"]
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
NASA's [Earth Observations archive](https://eol.jsc.nasa.gov/FAQ/#vector-cycles-used-for-shuttle-missions)
lists STS-118 among the missions with ground-derived orbital history
vectors. These are not onboard receiver fixes. This draft has not imported
those vectors or found a verified continuous reference from launch through
touchdown. Do not bridge a gap in those records and label it measured truth.
The [innovation dashboard](13-innovations-by-phase.md) demonstrates how to
report sample counts and availability using a separate synthetic benchmark.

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

## An actual historical footnote

NASA documents [Endeavour STS-118](https://www.nasa.gov/mission/sts-118/)
and its GPS-for-landing upgrade. The [NASA technical account of
operational GPS on entry](https://ntrs.nasa.gov/citations/20080014095)
identifies STS-118 as the first Shuttle flight with three GPS receivers
replacing its three TACAN units. Earlier configurations varied. The
[historical navigation overview](https://ntrs.nasa.gov/citations/20100039589)
describes multiple onboard and ground systems, so this one-receiver
narrative should not be read as a description of the real avionics.
