## Why I built it

I wanted to get better at Verilog by using it to describe the hardware inside a processor. So I gave myself some homework: build a RISC-V core from scratch and see if it could run real programs in simulation. I compared its results with a separate Python model and measured how much a branch predictor helped. I also introduced bugs on purpose to see what my tests would catch.

## Overview

A RISC-V CPU core written from scratch in Verilog. It implements the full
**RV32I** base integer instruction set on a classic 5-stage in-order pipeline
(IF, ID, EX, MEM, WB) and runs real software: the official `riscv-tests`
suite, hand-written hazard tests and C programs compiled with GCC.

The main focus is verification. Every program runs on the RTL **and** on an
independent Python instruction-set simulator, and the two retirement traces
must match instruction for instruction. Random programs extend the check, and
mutation testing checks the tests themselves by injecting bugs into the design
on purpose.

| | |
|---|---|
| ISA | RV32I (37 user-level instructions plus FENCE, ECALL, EBREAK) and read-only counters |
| Pipeline | 5 stages, single issue, in order |
| Hazards | EX/MEM and MEM/WB forwarding, write-through register file, 1-cycle load-use stall |
| Branches | resolved in EX, 64-entry BTB with 2-bit counters, 2-cycle mispredict penalty |
| Tools | Icarus Verilog, Verilator, GTKWave, RISC-V GNU toolchain (all free) |

## How the pipeline handles hazards

**Forwarding.** The forwarding unit compares the source registers of the
instruction in EX with the destinations in EX/MEM and MEM/WB. The youngest
producer wins and `x0` is never forwarded. The decoder reports whether an
instruction really reads `rs1` or `rs2`, so immediate bits can never cause a
false forward or a false stall.

**Load-use interlock.** Load data only exists at the end of MEM, too late for
an EX in the same cycle. The hazard unit freezes the PC and IF/ID for one cycle
and inserts a bubble, then the value is forwarded from MEM/WB.

**Control hazards.** Every instruction carries the next PC the front end
predicted for it. EX computes the actual next PC and a mismatch squashes the
two younger instructions. Comparing next PCs instead of taken or not taken
covers a wrong direction, a wrong target and a BTB hit on a non-branch with a
single comparator.

## Branch prediction results

The predictor is a direct-mapped 64-entry BTB with a 2-bit saturating counter
per entry. Both the predictor and a static not-taken baseline are built and
verified, so the gain can be measured directly:

| program | instructions | CPI static | CPI with BTB | speed-up |
|---|---:|---:|---:|---:|
| crc32 | 8,959 | 1.408 | 1.109 | 26.9% |
| fib (recursive) | 466,165 | 1.155 | 1.060 | 9.0% |
| matmul 12x12 | 202,582 | 1.368 | 1.059 | 29.2% |
| primes (sieve) | 344,284 | 1.498 | 1.078 | 39.0% |
| qsort (256 words) | 33,527 | 1.298 | 1.127 | 15.3% |

Loop-heavy code gains the most because the predictor removes 80 to 95 percent
of mispredicts. Recursive `fib` gains the least: most of its remaining
mispredicts are function returns from many call sites, which a BTB cannot
predict. A return-address stack is the next step.

## Verification

| layer | what it checks | result |
|---|---|---|
| Official riscv-tests | every instruction and its corner cases | 41 / 41 pass |
| Directed hazard tests | each forwarding path, interlock and flush case | 24 checks pass |
| C programs | real compiled code that checks its own answers | 5 / 5 pass |
| Lock-step against the ISS | PC, encoding, register write and store of every retired instruction | 1.07 M instructions, 0 differences |
| Constrained-random programs | dense dependencies, random memory traffic, loops, odd JALR targets | 500 seeds, 2.07 M instructions, 0 differences |
| Mutation testing | 17 realistic pipeline bugs injected one at a time | 17 / 17 detected |

The first mutation run found two real holes in the test suite: JALR with an
odd target was never exercised, and predictor bugs were invisible because the
pipeline always recovers. Both were closed with new tests and a performance
assertion based on a mispredict counter.

## Design decisions

* **Branches resolve in EX, not ID.** Resolving in ID would save one cycle per
  mispredict but puts a comparator and an adder after the register read. With
  a predictor the CPI is already at most 1.13, so the simpler design won.
* **Write-through register file** instead of a third forwarding path: the same
  effect with less logic.
* **Retirement trace port.** Exposing PC, instruction, register write and
  memory write at retirement is what makes the lock-step checker possible, and
  it costs nothing in synthesis when unused.

## What is next

A return-address stack, the M extension, synchronous block RAM for an FPGA
build with Yosys, and formal checks with riscv-formal.
