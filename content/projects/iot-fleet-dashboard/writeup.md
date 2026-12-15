## The question behind it

If I had a thousand sensors, I’d want to open one page and see which ones needed my attention. Is a room getting hotter? Is a battery running low? Did a sensor go quiet because nothing changed, or because it went offline? I built a dashboard that brings those answers together and lets me send a command to an individual device.

I built the whole path so I could see what happens between a sensor reading and an update on screen. I started with the firmware, wrote the MQTT client and broker that pass messages between devices and the backend, and built the dashboard on top. I ran the same firmware in a simulated ESP32 and across a simulated fleet of a thousand nodes.

## Overview

A complete IoT monitoring system, built from the firmware up and run entirely in simulation. Sensor nodes
(an ESP32 in the Wokwi simulator, plus up to thousands of simulated nodes running the same firmware code)
publish telemetry over MQTT to a broker written for this project. A backend stores it, raises alerts,
and pushes live updates to a web dashboard, which can send commands back to individual devices.

Every layer is written here: the device firmware in C, an MQTT 3.1.1 client in C, an MQTT 3.1.1 broker,
the backend, and the browser dashboard. The runtime needs nothing beyond Python 3, a C compiler and a
web browser.

## Headline results

| Headline result | Value |
|---|---|
| Fleet of 1000 nodes at 1 Hz | 996 messages/s ingested, 0 lost, p99 ingest latency 2 ms |
| Stress, 1000 nodes up to 50 Hz | about 43,000 messages/s before the backend saturates one core, 0 lost |
| Crash detection (Last Will) | median 1 ms or less from link drop to alert |
| Silent failure detection (keep-alive 10 s) | 14.2 to 15.1 s, as the 1.5 x keep-alive rule predicts |
| Command round trip (dashboard to device and back) | p50 0.36 ms, p99 1.25 ms with 500 nodes online |
| Report by exception (0.2 C deadband) | 10 messages/hour instead of 3600, no loss of accuracy |
| Verification | 148 C checks, 168 Python tests, 7 JS tests; random tests against reference models; 39/39 injected bugs caught |

All numbers come from `make bench` on a 4-core Intel Xeon at 2.3 GHz; raw data is in [results/](https://github.com/j3farsale7/iot-fleet-dashboard/blob/main/results).

## Design decisions and trade-offs

**One firmware core, two targets.** `fw_core` and `mqtt_lite` have no heap, no floating point and no OS
calls; the ESP32 sketch and the simulator only provide sensors, a clock and a socket. So the code that
runs in Wokwi is the code that the test suite checks on a PC, bit for bit, and the simulator can run
thousands of real firmware instances on a laptop. The cost is a little glue code on each side.

**Fixed-point filtering.** A Q16 EMA with C99 truncating division is exact and portable, which is what
makes bit-exact differential testing possible. Floating point would be simpler to write but would need
tolerances in every comparison.

**Report by exception.** With the default 0.2 C deadband a node sends about 10 messages per hour instead of
3600, and the error seen by the server does not grow, because sensor noise already dominates
([figure](https://github.com/j3farsale7/iot-fleet-dashboard#report-by-exception)). The heartbeat still guarantees a message every 30 s so silence can be
told apart from "nothing changed". The trade-off is a server view that lags real changes smaller than the
deadband.

**Writing the broker.** Mosquitto would be the production choice, and the system works with it unchanged
(it is in the test suite). A broker written here shows the protocol in depth and runs anywhere Python
does. It routes synchronously inside `data_received`: a message reaches every subscriber's socket before
the next packet is read, which gives ordering for free and makes the broker deterministic enough to test
against a reference model. It is about 2 to 3 times slower than Mosquitto ([table](https://github.com/j3farsale7/iot-fleet-dashboard#broker-throughput)),
which still leaves a large margin at fleet scale.

**One copy per client.** When several of a client's subscriptions match, the broker sends one copy at the
highest granted QoS (MQTT 3.1.1 allows this or one copy per subscription). Clients never see
duplicates, and the reference model encodes the same rule.

**Bounded memory everywhere.** Offline QoS 1 queues are capped at 1000 messages per session, QoS 0
messages to a client whose socket buffer passes 4 MB are dropped, a dashboard that falls 30 frames behind
is disconnected, and telemetry older than 24 hours is pruned. Each limit trades completeness for a
broker and backend that cannot be exhausted by one slow or dead consumer.

**Batched SQLite writes on a dedicated thread.** Rows are written every 250 ms in one transaction. Batched
inserts reach 149,000 rows/s against 8,300 rows/s for one transaction per row, and keeping disk work off
the event loop keeps latency flat.

**Coalesced push.** Sending every message to every browser would cost 1000 events/s per dashboard at fleet
scale. One frame per second with only the changed devices keeps the browser cost independent of the
message rate, at the price of up to one second of display delay.

**Standard library only at runtime.** The broker, backend and HTTP/SSE server use only the Python standard
library, so `git clone` and `make demo` are enough. The cost is a small hand-written HTTP layer instead of
a framework.

## Limitations and future work

- **No security yet.** No TLS, no authentication and no per-device topic permissions. A real deployment
  needs MQTT over TLS with per-device credentials or client certificates and an ACL on topics. Next
  step: username/password and ACLs in the broker, then TLS through Python's `ssl` module.
- **QoS 2 is not delivered as QoS 2.** Inbound QoS 2 is accepted and acknowledged correctly, but
  subscriptions are granted at most QoS 1. Telemetry and commands here do not need exactly-once delivery.
- **Persistent sessions live in memory.** They survive a client reconnect, not a broker restart.
- **One backend process.** The backend saturates one core at about 43,000 messages/s. Beyond that the
  ingest could be split across processes with MQTT shared subscriptions (an MQTT 5 feature), and SQLite
  could be replaced by a time-series database.
- **Commands are not retried.** A command to an offline device times out; it could instead be queued and
  delivered when the device returns, using a persistent session on the device side.
- **Latency is measured on one machine** with a 1 ms clock, so it shows software overhead, not network
  delay. Across real networks clock offset between devices and server would need correcting (the
  firmware already syncs NTP).
- **Simulated sensors.** The sensor model is synthetic (daily cycle, noise, heat episodes, battery
  drain). Recorded real sensor traces would make the deadband study more realistic.
- **Future features:** over-the-air firmware update through the command channel, device groups and
  fleet-wide commands, alert notifications by email or webhook, and a hosted read-only demo.

## Full write-up and code

The repository has the architecture, how it works, the complete verification and results tables, and a step-by-step guide to running it: [github.com/j3farsale7/iot-fleet-dashboard](https://github.com/j3farsale7/iot-fleet-dashboard).
