## Why I built it

I wanted to get comfortable with Proteus so I could try out a design before building it. Back home, I’d thought about what happens when somebody fires into the air and a bullet lands on a rooftop solar panel. That got me thinking about a cover that could close over the panels. In Proteus I focused on how the cover moves and locks, using bright light as a stand-in for hot conditions.

The fun part was writing the Python for the Raspberry Pi. I gave myself a harder problem by adding a proximity sensor to trigger the lock if someone came close and a button to operate the cover manually. That gave me practice deciding what the system should do when the sensors and the button ask for different things.

## Overview

A hardware system, built around a **Raspberry Pi 3**, that protects solar panels. It detects possible theft with an infrared proximity sensor, protects the panels from overheating using light sensors, covers and uncovers them with DC motors, and shows what it is doing on an LCD. A push button gives manual control. It was simulated in Proteus and developed at Tartous University, supervised by Eng. Ali Rustom.

## How it works

| Situation | What the system does | LCD message |
|---|---|---|
| Something comes within about 80 cm | Locks the cover | `Caution! Please Check` |
| Light above 900 lux | Covers the panels to stop overheating | `Covering P1 TOO HOT weather` |
| Button pressed while unlocked | Locks and covers the panels | |
| Button pressed while locked | Unlocks and uncovers the panels | |

## Hardware

| Component | Role |
|---|---|
| Raspberry Pi 3 | Main controller |
| Grove luminance sensor x2 | Measure light intensity |
| Grove infrared proximity sensor | Detects nearby objects (possible theft) |
| DC motors x2 | Move the panel covers |
| Adafruit servo motor HAT | Drives the locking mechanism |
| LCD RGB display | Visual feedback |
| Button breakout board | Manual cover and uncover |

## Design decisions and trade-offs

| Decision | Why | Cost |
|---|---|---|
| Light level as the overheating signal | Works with the default Proteus library only, and follows the same idea as a heat sensor | Indirect: bright but cool days also trigger it |
| State-based control logic | Clear rules for every combination of sensors and button | Every new sensor adds states |

## Full write-up and code

Wiring diagram, hardware setup, presentation and simulator files: [github.com/j3farsale7/Solar-Panel-Protection-System](https://github.com/j3farsale7/Solar-Panel-Protection-System)
