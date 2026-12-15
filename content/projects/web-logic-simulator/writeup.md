## Why I built it

I wanted to use the web skills I’d taught myself to explore something I’d studied in college. With digital logic, that meant building a tool where I could wire up gates, change an input and see what happens over time. Once I had the circuit running in the browser, I could export it as Verilog and check whether Icarus Verilog agreed with the simulator I’d written.

## Overview

A digital logic simulator that runs in the browser. You draw a circuit with gates, flip-flops, tri-state buffers and your own subcircuits, and it simulates with real gate delays: four-valued logic (0, 1, x, z), inertial delays that filter short pulses, glitches, oscillation and bus conflicts. You can watch the waveforms live, get a truth table or the critical path, and export the design as structural Verilog with a testbench.

The simulation engine is checked against two independent references: a slow time stepped reference model written from the definitions, and Icarus Verilog running the exported design. Both are compared net by net, nanosecond by nanosecond, on thousands of random circuits.

## Headline results

| Headline result | Value |
|---|---|
| Random circuits checked against the reference model (every net, every ns) | 1,200 circuits, 18.7 million net values, **0 mismatches** |
| Exported circuits simulated in Icarus Verilog and compared with the engine | 1,214 circuits; **all 561 race-free runs match exactly** |
| Deliberately injected bugs caught by the test suite | **24 / 24** |
| Engine throughput (Node.js 22, one core) | 2.2 to 4.7 million events per second, 52,000 gate circuit in 0.4 s |
| Speed-up over time stepped simulation (same results) | about 75x |
| Static timing bound against simulated settle time | 0 violations in 300 circuits |
| Dependencies | none (plain ES modules, no build step) |

## Design decisions and trade-offs

**No framework and no build step.** The app is plain ES modules and SVG. It can be hosted as static files (GitHub Pages) and the exact same core files run under Node.js for testing. The cost is writing the editor's interaction code by hand (about 1,000 lines).

**SVG for the circuit, canvas for the waveforms.** SVG gives free hit testing for pins, wires and components, and the same renderer produces the figures in this README. While the simulation runs only CSS classes change, so a frame costs very little. Waveforms can have thousands of segments, so they go on a canvas.

**Match Verilog semantics rather than invent new ones.** Gate delays, x/z handling, `posedge` and wire resolution all follow Verilog. That makes the export trustworthy and gives a free, independent oracle (Icarus) for testing. The price is inheriting some Verilog oddities, for example a flip-flop with an unknown reset (`if (rst)` with rst = x) takes the data branch.

**Inertial delay for gates, transport for flip-flops.** Inertial delay models real gates filtering narrow glitches; transport delay for flip-flops keeps every clocked value, which is what an `<= #d` assignment does.

**Flatten for simulation, keep hierarchy for export.** A flat netlist with typed arrays (CSR fanout lists, `Uint8Array` values) keeps the inner loop fast; ports become union-find aliases so they cost nothing. The Verilog stays readable because export works on the hierarchical document instead.

**Event-driven instead of time stepped.** In random circuits only about 1.7% of components need evaluating per time unit, so the event-driven engine is about 75 times faster than evaluating everything every nanosecond (measured below). The time stepped approach is kept as the reference model precisely because it is simple enough to trust.

**Integer time.** Delays are whole nanoseconds. This keeps event times exact and makes "same time step" well defined, which matters for the race analysis below.

## Limitations

- **Tri-state with an unknown enable.** Verilog drives a weak "L" or "H" (0 or z, 1 or z); this simulator gives plain x. They only differ when that wire has another driver. Random Icarus tests therefore drive tri-state enables from switches.
- **Single bit wires.** There are no multi-bit buses; a hex display takes four separate wires.
- **One delay per gate.** No separate rise and fall delays, and no wire delays.
- **Clocks only at the top level.** Inside a subcircuit, use an input port and connect a clock to it.
- **Verilog races.** As described above, a design whose result depends on event order inside a time step can legally differ from Icarus. The engine reports such races in the test harness, not yet in the editor.
- **Layout.** Wires use a simple three segment route and can overlap; the automatic layout does not minimise crossings.
- **Desktop first.** The editor works with a mouse; touch screens are not tuned.

## Future work

- Multi-bit buses and splitters, with a bus view in the waveform.
- Separate rise, fall and turn-off delays (Verilog `#(r, f, z)`).
- Show detected races and the critical path live in the editor.
- Import of structural Verilog (the reverse of the export).
- Run the engine in a Web Worker for very large circuits.
- RAM, ROM and register file blocks, enough to build a small CPU.

## Full write-up and code

The repository has the architecture, how it works, the complete verification and results tables, and a step-by-step guide to running it: [github.com/j3farsale7/web-logic-simulator](https://github.com/j3farsale7/web-logic-simulator).
