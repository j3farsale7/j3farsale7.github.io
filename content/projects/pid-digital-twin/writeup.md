## Overview

A digital PID controller, a simulated "real" plant and its digital twin, all
running live in the browser. Pick a DC motor (speed or position loop) or a
heated room, tune the controller with sliders, inject faults into the real
plant and watch the twin flag them. The same page measures the step response,
draws the loop Bode plot with stability margins, autotunes the PID with a relay
experiment and identifies a model of the plant from data.

The numerical engine is plain JavaScript with no dependencies. It is checked
sample by sample against an independent Python reference model built on
SciPy, on 300 random plants and scenarios, and 20 deliberately planted bugs
are all caught by the test suite.

## Headline results

| What | Result |
|---|---|
| Plants | DC motor speed loop (3 states), DC motor position loop (3 states), two-mass room heating with 20 s dead time |
| Engine vs independent reference, 300 random cases | every trace sample, metric, margin, observer gain, relay result and ARX fit agrees; median relative error 1e-15 to 1e-13, worst 6e-9 |
| Bug injection | 20 of 20 planted bugs caught |
| Analytic unit tests | 18 of 18 pass (closed forms for ZOH, overshoot, phase margin, Riccati residual, PRBS period and more) |
| Twin fault detection (speed loop) | load step detected in 15 ms, driver degradation in 9 ms, sensor bias in 20 ms, no false alarms |
| Anti-windup (room warm up) | overshoot 20.3 % without, 0.58 % with back-calculation, settling 28.5 min down to 6.8 min |
| Identification | speed loop ARX fit 97.4 % on fresh validation data at the default sensor noise |

All numbers come from `make all` and are collected in
[docs/results/results.md](https://github.com/j3farsale7/pid-digital-twin/blob/main/docs/results/results.md).

## Design decisions and trade-offs

- **Plain JavaScript, no framework and no build step.** The page is static
  files, so it runs from any web server, works offline and deploys to GitHub
  Pages in one step. The same engine modules run in Node for the tests, so the
  code that is verified is exactly the code that runs in the browser.
- **Exact ZOH for the twin, RK4 for the real plant.** The twin must be fast
  and exact at sample instants (it also drives the Bode plot and the
  autotuner), and a matrix exponential gives that for any Ts. The real plant
  must accept nonlinear effects, so it uses a general ODE integrator. Using
  two different methods also gives a free cross-check between them.
- **Physics model and identified model share one representation.** Both
  become discrete state space (Ad, Bd, Cd, nd), so every tool works on either.
- **Kalman predictor instead of an open-loop twin.** An open-loop twin drifts
  (without bound for the position loop) and raises false alarms. The price is
  that a slowly varying fault can be partly absorbed by the observer.
- **Forward Euler integral by default.** It matches the common firmware
  ordering (output first, then update state) and gives a strictly causal
  integrator. Backward Euler and Tustin are offered and verified as well.
- **Back-calculation anti-windup by default.** In the warm-up test it settles
  2.4 times faster than clamping with the same overshoot.
- **Sample based settling time.** Interpolating the last band exit would look
  more precise but hides what the controller actually sees; rise time is
  interpolated because it is a crossing, not a band.
- **Seeded noise shared by both implementations.** Noise could have been
  excluded from the comparison, but replaying it bit for bit means quantisation
  and noise paths are verified too.
- **Tolerances set from measured error, with headroom.** The tolerances are
  at least 10 times the worst error seen so that CI is not flaky, and still
  tight enough that all 20 planted bugs fail them.

## Limitations and future work

- The real plant is still a model. Friction is a smoothed Coulomb term,
  there is no backlash, no PWM ripple and no current limit in the driver.
- Constant sensor bias is only flagged as a transient; adding a bias state to
  the observer or a CUSUM test on the innovation would detect it persistently.
- ARX is biased under coloured noise. Output-error or instrumental variable
  identification would fix the room model.
- The relay uses a symmetric relay around the steady state input; an
  asymmetric relay or FOPDT fitting would handle the unidirectional heater
  better.
- Dead time is an integer number of samples; fractional delay would need a
  modified Z-transform.
- Future work: a cascade (current, speed, position) motor controller, an MPC
  option next to the PID, fixed-point arithmetic to mirror an MCU, and
  connecting the twin to a real or Wokwi-simulated device over WebSerial.

## Full write-up and code

The repository has the architecture, how it works, the complete verification and results tables, and a step-by-step guide to running it: [github.com/j3farsale7/pid-digital-twin](https://github.com/j3farsale7/pid-digital-twin).
