## Why I built it

I studied CPU pipelines in Computer Electronic Systems Engineering, and I wanted more hands-on experience with what we'd learned in class. As I got deeper into web development, I wondered if I could use it to explore something from my own field. I took the RISC-V core I'd built in Verilog and brought it into the browser so I could write a program, step through it, and see what was happening in each stage.

## Overview

Write RISC-V assembly in a web page and watch a 5-stage pipelined RV32I CPU execute it one clock cycle at a time. The CPU is not a JavaScript model: it is the Verilog RTL of my [rv32i-pipeline-cpu](https://github.com/j3farsale7/rv32i-pipeline-cpu) project, translated to C++ by Verilator and compiled to WebAssembly with Emscripten. An independent instruction-set simulator runs next to it and checks every instruction the hardware retires.

## Headline results

| What | Result |
|---|---|
| Simulator fidelity | Verilator WebAssembly build is **cycle exact** with the Icarus testbench of the CPU repository: identical retirement traces and counters on 48 programs x 2 predictor settings (1.23 M cycles) |
| Lock-step checking | 0 divergences in 931,661 retired instructions (examples + 41 official rv32ui riscv-tests) and 1.88 M instructions from 2,000 random programs |
| Assembler | Byte-identical to GNU `as` + `ld` on all examples, 41 preprocessed riscv-tests, 60 random programs (~10,000 lines) |
| Disassembler | Identical to GNU `objdump` on 29,920 random instruction words |
| Bug injection | **38 / 38** injected bugs detected (17 RTL, 9 assembler, 5 disassembler, 7 reference ISS) |
| Page | 22 / 22 end-to-end checks in headless Chromium |
| Speed in the browser | 2.67 M cycles/s WebAssembly, 2.00 M cycles/s with the lock-step check on (Node 22, same engine as Chrome) |
| Download size | 209 KiB WebAssembly (76 KiB gzip) + 13 KiB loader, no frameworks |

## Design decisions and trade-offs

* **Run the real RTL instead of a JavaScript model.** A hand-written visual model would be smaller and faster, but it would show what I think the pipeline does, not what the Verilog does. Verilating the RTL means the page and the hardware cannot drift apart. The cost is a 209 KiB module and about 2.7 M cycles/s instead of tens of millions, which is far more than an interactive page needs.
* **Read internal signals with `--public-flat-rw` instead of adding debug ports.** The RTL stays byte-identical to the CPU repository (checked in CI). The cost is that signal names in the wrapper follow Verilator's naming scheme, and the flag disables some Verilator optimisations; measured cost is small compared with the per-call overhead.
* **Two models in one module instead of a runtime parameter.** `BP_ENABLE` is a Verilog parameter that Verilator folds into the model. Linking both variants roughly doubles the module size but keeps the RTL unchanged and gives an instant on/off comparison.
* **Lock-step checking in the page, not only in tests.** It costs about 25 % speed, but every program a visitor writes is verified, and a visitor who finds a bug sees exactly where.
* **No framework, no bundler.** Plain ES modules, one CSS file. The same modules run in Node for the tests, so the code that ships is the code that is tested.
* **GNU compatibility as the assembler specification.** Rather than inventing a dialect, the assembler must match GNU `as` byte for byte, which gives an unambiguous, automatically checkable reference. Where matching GNU would need linker relaxation (a conditional branch beyond 4 KiB is silently rewritten by GNU), it reports an error instead.

## Limitations and future work

* RV32I + read-only counter CSRs only, like the CPU: no M extension, no traps or interrupts, `ecall`/`ebreak` are no-ops, misaligned accesses are reported by the ISS as an error.
* Assembly only. Compiling C in the browser would need a RISC-V compiler in WebAssembly (for example clang); a good next step.
* The assembler reports conditional branches further than 4 KiB as errors instead of relaxing them like GNU does, and has no macros (`.macro`) or `.include`.
* At full speed the pipeline diagram shows only the last cycles of each frame; single-step for a complete picture.
* Future work: waveform view of selected signals, VCD export, C support via clang compiled to WebAssembly, and showing the predictor's BTB contents live.

## Full write-up and code

The repository has the architecture, how it works, the complete verification and results tables, and a step-by-step guide to running it: [github.com/j3farsale7/rv32i-web-sim](https://github.com/j3farsale7/rv32i-web-sim).
