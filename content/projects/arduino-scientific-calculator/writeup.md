## Overview

A scientific calculator built on the **Arduino Uno** with a **6x6 keypad**, a **16x2 LCD** and its own input parsing. I designed and simulated it in **Proteus**, then built and tested it on real hardware. It was a learning project in electronics and embedded C++.

## Features

| Group | Functions |
|---|---|
| Arithmetic | `+`, `-`, `*`, `/`, `^` |
| Trigonometry | `sin`, `cos`, `tan`, `sec`, `csc`, `cot`, with inverse and hyperbolic variants |
| Logarithms | `log`, `ln`, `e^x` |
| Other | `sqrt(x)`, `x!` (factorial), negative numbers |
| Memory | Save to and recall from `M1` and `M2` |
| Modes | Shift and Alpha keys for secondary functions |

## Hardware

| Component | Quantity |
|---|---|
| Arduino Uno | 1 |
| 6x6 keypad (custom layout) | 1 |
| 16x2 LCD | 1 |
| Jumper wires, resistors, breadboard | as needed |

## Design decisions and trade-offs

| Decision | Why | Cost |
|---|---|---|
| Simulate in Proteus first | Find wiring and logic mistakes before touching hardware | Proteus models do not match the real parts perfectly |
| One 6x6 matrix keypad | 36 keys on only 12 pins | Keys are scanned, so two keys at once are not supported |
| Shift and Alpha modes | More functions than there are keys | The user has to learn the modes |

## Full write-up and code

Two versions of the sketch, the Proteus projects, a presentation and a simulation video: [github.com/j3farsale7/Arduino-based-scientific-calculator](https://github.com/j3farsale7/Arduino-based-scientific-calculator)
