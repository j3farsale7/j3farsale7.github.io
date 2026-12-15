## Why I built it

I wanted to try something new on the web and put what I’d learned about networking in my ICT studies to use. A live dashboard let me do both. One question I wanted to explore was what happens if a link goes down and comes back between two checks. Could I still catch the interruption and show where it happened?

I built the collector and dashboard from the protocol level up. SNMP lets the platform ask routers for their counters and receive alerts when a link changes. NetFlow records show where traffic is going. In one simulator test, router alerts caught all ten one-second outages. Checking every five seconds caught two. I also ran the platform in a Mininet lab with real monitoring software to see how it behaved outside the simulator.

## Overview

A small network monitoring system in the spirit of Zabbix or LibreNMS, built
from the protocol level up and verified against independent references. It
polls routers over SNMP, receives SNMP traps and NetFlow v5 records, discovers
the layer-3 topology by itself, turns raw counters into traffic rates, raises
alerts and shows everything live in a web dashboard.

It runs against two kinds of network:

* a **simulated network** (event-driven fluid model with real SNMP agents on
  UDP), which runs anywhere Python runs, including plain Windows, and
* a **Mininet lab** in which every router is a Linux network namespace
  running the real **net-snmp** agent and **softflowd** NetFlow exporter.

The collector, codec and web UI use only the Python standard library.

## Headline results

| What was measured | Result |
|---|---|
| Rate accuracy vs simulator ground truth, 4,320 rates | worst error **0.00008 %** (agent-time method) |
| Same rates computed from the poller's own clock, 0 to 40 ms reply delay | p99 error **7.7 %** |
| Rate accuracy vs Linux kernel counters, Mininet + net-snmp, steady traffic | p99 **0.23 %**, worst **0.25 %** |
| Same, with net-snmp's default 3 s counter cache left on | median **40 %** off |
| 1 s link flaps detected (simulator, 5 s polling) | traps **10/10**, polling only **2/10** |
| Trap detection latency (simulator) | mean **1.3 ms** |
| Poll cycle, 1,000 routers / 4,000 interfaces, one CPU core | **0.83 s** |
| Topology discovery | all links found in every run (11/11 Mininet, up to 1,500/1,500 simulated) |
| Tests | **63** passing (vectors, randomised, interop, end to end) |
| Deliberately injected bugs caught by the tests | **32/32** |

## Design decisions and trade-offs

| Decision | Why | Cost |
|---|---|---|
| Own BER/SNMP implementation instead of pysnmp | shows the protocol work, no dependencies, runs on any Python 3.9+ | had to be verified carefully (see below); no SNMPv3 |
| Rates from agent sysUpTime, not poller time | removes network and scheduler jitter from the rate: 0.00008 % vs 7.7 % p99 error under 0 to 40 ms jitter | needs sysUpTime in the same PDU, hence the GETBULK non-repeater |
| One snapshot per request in the simulated agent | all varbinds describe the same instant, like a well-behaved device | each request rebuilds the MIB (about 0.2 ms per router) |
| Fluid, event-driven simulator | exact counters at any instant, so an exact reference for testing; thousands of routers on a laptop | no packets, queues or TCP dynamics; max-min sharing approximates TCP |
| Bounded poll concurrency (64) | 250 devices polled all at once overflowed the UDP receive buffer: 2.1 s cycles and 170 retries; bounded, 157 ms and none | a tiny bit of extra latency for very large inventories |
| Traps and polling together | traps catch short flaps in milliseconds, polling catches what traps miss (lost UDP, agents without traps) | two code paths to keep consistent |
| L3 discovery from ipAddrTable | works with any SNMP router, including net-snmp on Linux | cannot see layer-2 switches; LLDP-MIB would add that |
| Static routes recomputed centrally in the Mininet lab | no routing daemon to install; routes are identical to the simulator's | the lab does not exercise a real routing protocol |
| SQLite and plain JavaScript | standard library only, works offline | not built for months of retention or many users |

## Limitations and future work

* SNMPv1/v2c only; SNMPv3 (USM authentication and privacy) is the obvious
  next step for real networks.
* The simulator is a fluid model: no packet loss, queues, latency or TCP
  behaviour, so discard and error counters stay at zero.
* Discovery is layer 3 only; LLDP-MIB would add switches and layer-2 links.
* The Mininet lab uses centrally computed static routes; running FRR (OSPF)
  in the namespaces would make reconvergence part of the experiment.
* NetFlow v5 only (IPv4, fixed fields); IPFIX/NetFlow v9 templates and sFlow
  are natural extensions.
* Storage is a single SQLite file with simple averaging; long retention would
  need proper rollups or a time-series database.
* No authentication on the web UI; it binds to localhost by default.

## Full write-up and code

The repository has the architecture, how it works, the complete verification and results tables, and a step-by-step guide to running it: [github.com/j3farsale7/network-monitoring-platform](https://github.com/j3farsale7/network-monitoring-platform).
