## Overview

A complete 5G standalone network on one laptop, with a web control panel to run it.
The [Open5GS](https://open5gs.org) core and the [UERANSIM](https://github.com/aligungr/UERANSIM)
gNB and phones run in Docker Compose. From the panel you add subscribers to the core database,
power simulated phones on and off, send traffic through their GTP-U tunnels, and watch every
registration and PDU session as a live ladder diagram. The diagram comes from a NGAP, 5G NAS
and PFCP decoder that I wrote from the 3GPP specifications, using only the Python standard library.

## Headline results

| Headline result | Value |
|---|---|
| End-to-end checks against the live stack | **28 / 28 pass** (subscribers, attach, ping, iperf3, wrong key, unknown subscriber, deregistration, call flow) |
| Decoder against Wireshark (tshark), frame by frame | **636 N2 frames and 260 N4 frames agree**, every NGAP, NAS and PFCP field compared |
| Decoder against pycrate (independent ASN.1 and NAS codec) | **798 tests pass**, including 300 random messages per generator (5000 with `make test-long`) |
| Bug injection | **36 / 36 planted bugs caught** by the test suite |
| Phones attached at once | 1, 4, 8 and 16: **all attached** with a PDU session and working user plane |
| Fuzzing | 3 crash bugs found and fixed; 9 000 malformed messages per `make test` run (600 000 in a long run) raise only `DecodeError` |

## Design decisions and trade-offs

| Decision | Why | Cost |
|---|---|---|
| Write the decoder myself instead of calling tshark at runtime | Shows the protocols are understood, keeps the panel image small and fast, gives full control of subscriber tracking | Only the fields the panel needs are decoded; tshark and pycrate are used as test oracles to keep it honest |
| Build Open5GS and UERANSIM from pinned upstream tags in my own Dockerfiles | Reproducible, nothing depends on third-party images that can change | First `make images` takes about 10 to 20 minutes |
| NEA0 preferred in the AMF | NAS stays readable in the captures without exporting keys | Not how a production network is configured; integrity protection is still on |
| UE agent over HTTP instead of mounting the Docker socket | The panel cannot control the host; the agent only starts `nr-ue` with validated inputs | One more small service |
| Capture sidecars in the NF namespaces | Works the same on Linux and Docker Desktop, needs no host network mode | Only N2 and N4 are captured, not the SBI or N3 |
| Static IPs | The Open5GS and UERANSIM configs are plain files anyone can read | The subnet 10.33.0.0/24 must be free on the machine |
| Latency taken from capture timestamps | Measures what the network did, not how long the HTTP API took | Both sidecars must use the same clock, which they do since they share the kernel |

## Limitations and future work

- **Only N2 and N4 are captured.** The SBI (HTTP/2 with HPACK) and N3 (GTP-U) are not decoded.
  An HTTP/2 decoder would show the AMF to AUSF to UDM authentication chain in the same ladder.
- **NAS ciphering must be NEA0 to be decoded.** Supporting NEA2 would mean deriving the keys
  from K and OPc (the panel knows them) and running AES-CTR. This is a natural next step.
- **Partial decoding.** The decoder covers what the panel shows. Unknown NAS IEs are skipped,
  not decoded.
- **Single gNB and AMF.** No handover or paging scenarios yet. UERANSIM supports a second gNB,
  so an Xn or N2 handover demo is possible.
- **Captures grow without limit** while the stack runs. `make clean-captures` resets them;
  rotating files would be better for long sessions.
- **Results from a 1-CPU emulated environment** (see [Results](https://github.com/j3farsale7/5g-core-control-panel#results)). Rerun `make bench`
  on your own machine for representative times.

## Full write-up and code

The repository has the architecture, how it works, the complete verification and results tables, and a step-by-step guide to running it: [github.com/j3farsale7/5g-core-control-panel](https://github.com/j3farsale7/5g-core-control-panel).
