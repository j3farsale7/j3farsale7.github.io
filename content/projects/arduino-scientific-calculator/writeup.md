## Why I built it

I'd always wondered how a calculator connects so many keys to a small board. I learned how a keypad matrix works and made my own six-by-six layout. Each key sits where a row and a column meet, so 36 keys only need 12 pins.

Then I wanted to understand what happens after a key press. I wrote the logic that reads an expression, handles the Shift and Alpha keys, and picks the calculation to run. I used Arduino libraries for the keypad and display and the standard math library for math routines. Putting those pieces together myself helped me understand how a calculator goes from a button press to an answer. I tried it first in Proteus and then on a real Arduino Uno.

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
