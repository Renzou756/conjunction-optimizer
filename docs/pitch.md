# Pitch: Collision-avoidance decision optimizer

## The pitch

Build a decision optimizer for satellite collision avoidance. Given a conjunction warning (a Conjunction Data Message, or CDM), it finds the minimum-Δv burn that keeps the collision probability (Pc) at or below 1e-4 without creating a new close approach with another object. A calibrated risk model, trained on real ESA warning histories, forecasts how the risk will evolve and feeds the optimizer. The showpiece is an interactive simulator where the user plays satellite operator: threats appear, the uncertainty ellipse shrinks as warnings arrive, burn options are laid out with fuel costs, and the user decides.

## The problem and why it matters

Low Earth orbit is crowded, and operators get conjunction warnings constantly. Each warning is a series of CDMs issued in the days before the time of closest approach (TCA). Early CDMs carry large uncertainty; later ones are sharper but leave less time and need more fuel to act. NASA's conjunction-assessment practice uses Pc = 1e-4 as the usual maneuver threshold ([NASA CA Handbook](https://ntrs.nasa.gov/api/citations/20230002470/downloads/CA_Handbook_CM%20Version%202-24-23.docx.pdf)).

The operator faces a hard trade-off under uncertainty:

- **Act early** on a risk that may fade as tracking improves, wasting fuel, which is satellite lifetime.
- **Wait** for better data, and risk a larger, rushed burn or a collision.
- **Burn** without checking the new trajectory, and risk moving into a different object's path.

Today much of this is still analyst judgement over spreadsheets and repeated hand-designed simulations. A tool that forecasts the final risk and returns the cheapest safe burn, with its trade-offs visible, is directly useful, and the stakes (a debris cloud) are easy for anyone to grasp.

## Novelty and closest prior work

The angle: join two halves that the literature treats separately. One half forecasts the final risk from a real warning history; the other plans an optimal burn for a known encounter. This project plans the burn on the forecast, decides when to act, checks for new close approaches, and is scored on held-out real events.

| Prior work | What it does | What it leaves open |
| --- | --- | --- |
| [ESA Kelvins Collision Avoidance Challenge](https://kelvins.esa.int/collision-avoidance-challenge/) and [Uriot et al. (2022)](https://arxiv.org/abs/2008.03069) | ML competition: predict the final risk of an event from its early CDMs | Prediction only, no maneuver decision; "use the latest risk" was hard to beat |
| [Bombardelli & Hernando-Ayuso (2015)](https://core.ac.uk/download/148671519.pdf) | Analytical optimal impulsive avoidance burn in LEO | Assumes the encounter and covariance are known; no forecasting, no real CDM test |
| [Vega et al. (2025)](https://arxiv.org/abs/2510.19058) | Convex (SDP) low-thrust maneuver with a Pc constraint | Validated on one simulated CDM, not on real event histories |
| [De Vittori et al.](https://re.public.polimi.it/retrieve/60993700-1f0d-41d4-b854-f0ad10f9f1fb/DEVIA02-23.pdf) and [multi-impulse convex formulations](https://ar5iv.labs.arxiv.org/html/2101.07403) | Efficient maneuver optimization methods | Same: the risk input is taken as given |
| Collision-avoidance MDP and RL papers | Learn act-or-wait policies in simulation | Mostly synthetic encounters; this project avoids the RL framing |

What is new here:

1. **Forecast-aware burns.** The burn is sized against a calibrated forecast of the final Pc, with its uncertainty, rather than the latest CDM alone.
2. **When, not only how much.** Burn time is a decision variable, so the optimizer can recommend waiting for the next CDM when that is cheaper and still safe.
3. **Secondary screening.** Each candidate burn is screened against real catalogue objects so the fix does not create a new close approach.
4. **Real held-out scoring.** Decisions are replayed on held-out real ESA events and judged against what the final CDM later showed.

## Data sources

| Source | What it holds | Role |
| --- | --- | --- |
| [ESA Kelvins CDM dataset](https://zenodo.org/records/4463683) (CC BY 4.0, about 221 MB; [data page](https://kelvins.esa.int/collision-avoidance-challenge/data/)) | 15,321 real conjunction events and 199,082 CDMs from 2015 to 2019, 103 fields each: time to TCA, miss distance, relative position and velocity in the radial, along-track and cross-track frame, covariances of both objects, object type, and the CDM's own risk (log10 Pc) | Trains and tests the risk model; supplies real encounter geometry and covariance for the optimizer's held-out test |
| [CelesTrak GP data](https://celestrak.org/NORAD/documentation/gp-data-formats.php) | Current orbital elements for the public catalogue (JSON, CSV, OMM, TLE) | Real orbits for the simulator's satellite and spawned threats; catalogue for secondary screening |
| [CelesTrak SOCRATES](https://celestrak.org/SOCRATES/) | Daily list of predicted close approaches among catalogued objects | Realistic threat geometries to spawn in the simulator, and a sanity check on screening |
| [NASA CA Handbook](https://ntrs.nasa.gov/api/citations/20230002470/downloads/CA_Handbook_CM%20Version%202-24-23.docx.pdf) and the [TraCSS CDM spec](https://www.space.commerce.gov/wp-content/uploads/2026/01/TraCSS-Spec-001-v2.1_CDM.pdf) | Operational thresholds, Pc methods and CDM field definitions | Sets the 1e-4 threshold and the hard-body-radius and Pc conventions |

Facts about the ESA data that shape the design ([Uriot et al.](https://arxiv.org/abs/2008.03069)):

- It is anonymized: no absolute dates, no object identities, positions relative to the target. Secondary screening therefore runs only in the simulator, on CelesTrak orbits.
- CDMs after a real maneuver were removed, so the data shows how risk evolves when nobody acts.
- No event in it is a real collision. Any "crash" in this project is a simulated draw from the uncertainty, and the app must say so.
- The official test set has about 2,167 events, 150 of them high-risk; the high-risk set is small and unevenly spread across missions.

## Technical approach

Three components: a risk model, an optimizer and a simulator.

1. **Encounter geometry and Pc.** From a CDM's relative state and the two covariances, build the encounter (b-)plane and compute Pc with the standard short-encounter 2D integral (Foster or Chan method) over a hard-body radius. First milestone: reproduce the CDM's own risk value across the dataset; this validates the geometry before anything else is built on it.
2. **Calibrated risk model.** Given the CDMs received so far for an event, predict the distribution of the final Pc and of the final covariance size. Start from the strong "latest risk" baseline, then add gradient-boosted or sequence models over the CDM history (trends in miss distance, covariance shrinkage, time to TCA, object type). Wrap the output in conformal prediction so a stated 90% interval contains the final value about 90% of the time. A second, simpler model learns how covariance shrinks as TCA nears; the simulator uses it to shrink the uncertainty ellipse realistically.
3. **Burn optimizer.** Decision variables are the burn time t_b and the impulsive Δv vector (mostly along-track, which is cheapest). Map Δv to a b-plane displacement through the linearized relative-motion state-transition matrix. Then:

```latex
\min_{t_b,\;\Delta \mathbf{v}} \;\lVert \Delta \mathbf{v} \rVert \quad \text{s.t.}\quad P_c^{(q)}\!\left(\Delta \mathbf{v}, t_b\right) \le 10^{-4}, \qquad \min_{j} d_j\!\left(\Delta \mathbf{v}, t_b\right) \ge d_{\text{safe}}
```

Here P_c^(q) is an upper quantile of the forecast final Pc (robust to the risk model's uncertainty) and d_j is the post-burn miss distance to each other catalogue object j over the screening window. Solve with SLSQP or a convex relaxation, check against the analytical optimum of Bombardelli & Hernando-Ayuso, and run secondary screening by propagating the new orbit with SGP4 or a numerical propagator. Output a small menu: the cheapest safe burn, a more conservative burn, "wait for the next CDM", and "do nothing", each with Δv, propellant mass (rocket equation from the satellite's mass and engine Isp), residual Pc and new closest approach.

4. **Simulator.** A satellite on a real CelesTrak orbit; an engine spawns threats from real catalogue orbits (seeded from SOCRATES geometries); a stream of synthetic CDMs whose covariance shrinks according to the learned model. After the user's choice, the sim draws the "true" relative position from the final uncertainty and reports hit or miss, labelled as a simulated outcome.

## Evaluation and held-out test

The real question is whether planning on a forecast of the final risk lets an operator burn less, and less often, without letting dangerous events through. Comparing against how operators decide today is that question, so it is the one comparison in the project.

**Split.** Develop on the ESA training events. Hold out the official test events, and also report a mission-grouped split (whole missions held out), since the paper found mission imbalance distorted the competition. Freeze models and write pass criteria before the one test run.

**Test 1, risk-model calibration.** On held-out events, from CDMs at least 2 days before TCA: error on the final log10 Pc, recall of high-risk events (final Pc ≥ 1e-4 and ≥ 1e-6), and interval coverage. Beat or match "latest risk" on error while staying calibrated.

**Test 2, decision replay.** For each held-out event, run the full decision at each CDM using only data available then. Judge the outcome against the event's final CDM, which plays the role of "truth revealed later":

| Metric | Meaning |
| --- | --- |
| Missed dangers | Events whose final Pc ≥ 1e-4 where the plan left the post-burn final Pc above 1e-4 |
| Unnecessary burns | Burns on events whose final Pc ended below the threshold anyway |
| Total Δv and propellant | Fuel spent across all held-out events |
| Lead time | How early the decision was made |

Compare against two operational policies: "burn when the latest Pc crosses 1e-4, sized on the latest CDM" and "wait for the last CDM, then burn".

**Test 3, optimizer correctness.** On synthetic encounters with known answers, the optimizer matches the analytical minimum-Δv within a stated tolerance, and secondary screening catches planted conflicts.

Candidate pass criteria to settle in planning: zero missed dangers on the held-out set, and fewer unnecessary burns or less total Δv than the latest-Pc policy.

## Demo

An interactive simulator where the user plays satellite operator:

- **Orbit view.** A 3D globe with the user's satellite on a real orbit. The engine spawns a threat drawn from real catalogue orbits, and its path toward the encounter is shown.
- **Uncertainty ellipse.** The collision probability is drawn as an uncertainty ellipse on the encounter plane, with the hard-body circle at the centre. As each new warning arrives the ellipse shrinks and shifts, and the Pc readout and a Pc-over-time chart update against the 1e-4 line.
- **Options panel.** Burn options laid out with Δv, propellant used, fuel left as satellite lifetime, residual Pc against the threshold, and the closest new approach to any other object. "Wait for the next warning" and "do nothing" are options too.
- **Decision.** The user accepts a burn (and picks which), waits or ignores. The sim keeps running past TCA and shows whether there was a collision, clearly labelled as a simulated draw from the uncertainty, since no real collisions exist in the data.
- **Replay mode.** Step through a held-out real ESA event warning by warning and compare the user's call, the optimizer's call and what the final warning showed.

## Stack

Python with pandas, LightGBM or PyTorch and MAPIE for the risk model; NumPy and SciPy (or CVXPY) for the optimizer; sgp4 and Skyfield (Orekit for higher-fidelity propagation if needed) for orbits; FastAPI backend; a React front end with CesiumJS or three.js for the globe and a 2D plot for the encounter plane; pytest and GitHub Actions CI.

## Rough phases

1. **Data and geometry.** Load the ESA data, build the encounter-plane geometry, reproduce the CDMs' own Pc values, and freeze the splits.
2. **Risk model.** Baselines, the calibrated forecaster and the covariance-shrink model, checked on development events only.
3. **Optimizer.** Minimum-Δv burn with burn timing, robust Pc constraint, secondary screening, validated on synthetic cases with known answers.
4. **Held-out test.** One run of Tests 1 and 2 against the pre-written criteria, with a short write-up.
5. **Simulator.** Globe, ellipse, options panel, decision loop, replay mode and the deployed link.

## Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Hard-body radius or some geometry fields missing from the anonymized CDMs | Back out the radius from the reported Pc; flag events where it cannot be reproduced |
| Few high-risk test events (about 150) | Report confidence intervals; add the mission-grouped split |
| "Latest risk" is a tough baseline | A tie is still a result; the decision replay can win on fuel even with equal forecasts |
| Linearized burn model is inaccurate for late burns | Check against numerical propagation; restrict burn windows |
| No real collisions to validate the crash outcome | State it in the app and the write-up; the crash is a simulated draw |
| Screening only possible on CelesTrak objects, not on anonymized ESA events | Run screening in the simulator; say so in the evaluation |

## Why it stands out in a portfolio

It is a real operations problem in a field recruiters find exciting, built on real ESA conjunction data and real orbits. It joins machine learning (a calibrated forecaster), constrained optimization and orbital mechanics, and it is scored on held-out real events against how operators decide today. The demo is memorable within seconds: an ellipse shrinking toward a satellite, a fuel bill for each choice, and a decision that is yours to make.
