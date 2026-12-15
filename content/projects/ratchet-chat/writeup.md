## Why I built it

I wanted to get more comfortable with encryption, so I built a little chat app in the browser as a hobby project. I was curious about what happens between typing a message and someone else reading it. The inspector gave me a way to watch the encryption state change and see the encrypted data the relay passes along. It was a hands-on way to explore one of the questions I think about when building for the web: who can read the data as it moves through the system?

## Overview

End-to-end encrypted chat in the browser, built from the protocol up.
Two users exchange messages through a Node.js relay that only ever sees
ciphertext. Session setup uses **X3DH** key agreement and every message is
protected by the **Double Ratchet**, the same design family as Signal, written
here on top of the browser's WebCrypto API. The WebSocket server (RFC 6455) is
also implemented from scratch, so the project has **zero npm dependencies**.

## Headline results

| Headline result | Value |
|---|---|
| Automated tests | **56**, all passing, about 8 s |
| Independent reference implementation | Python (`cryptography` / OpenSSL), interoperates with the JavaScript code in both directions |
| Random adversarial conversations | 190 per run (150 JS to JS, 40 JS to Python): 8,790 messages, 4,032 delivered out of order, 1,002 dropped, 1,393 replays and 1,090 tampered messages, all handled correctly |
| Bug injection | **27 of 27** deliberate bugs caught by the tests |
| Cost per message | 0.22 ms encrypt, 0.23 ms decrypt, 0.93 ms for a reply that triggers a DH ratchet step |
| Relay throughput | about 2,900 encrypted messages per second on 4 cores, all clients and the server in one process |
| Wire overhead | 185 bytes for a short message (64-byte padding buckets) |

## Design decisions and trade-offs

| Decision | Why | Cost |
|---|---|---|
| Use WebCrypto primitives only, implement no cryptographic algorithm | Hand-written crypto is where real systems break. The project's depth is in the protocol and its verification, not in reimplementing curves. | Needs a recent browser with X25519 and Ed25519 in WebCrypto. |
| Separate Ed25519 and X25519 identity keys instead of XEdDSA | WebCrypto has no XEdDSA. The signed prekey signature covers the DH identity key, so the two cannot be split apart. | 32 extra bytes in bundles and the X3DH header. |
| Transactional decryption (work on a copy, commit on success) | A forged message must never advance or corrupt a session. | One shallow copy of the state per message. |
| Repeat the X3DH header until the first reply | The session still gets set up if the first message is lost or reordered. | 193 extra bytes on early messages (see the overhead figure). |
| Several session records per contact | Two users who start a conversation at the same moment both end up with working sessions. | Trial decryption across up to five records for messages without an X3DH header. |
| 64-byte padding buckets | Hides exact message length from the server. | Up to 64 bytes per message. |
| Serialise all protocol operations in the client | Two sends started at once would otherwise read the same chain state and reuse a message number. A bug-injection test proves this matters. | Encryption is sequential per client. |
| WebSocket server written from scratch | No dependencies to trust or update, and it is a good protocol exercise. It is tested against the RFC examples and against Node's independent WebSocket client. | Fewer features than a mature library (no compression, no subprotocols). |
| Relay state in memory | Keeps the server small and easy to reason about. | A restart forgets usernames, bundles and queued messages. |
| Trust on first use with identity pinning | Same model as common messengers; a later key change is refused and shown as a warning. | First contact relies on users comparing safety numbers. |

## Limitations and future work

* **Code delivery trust.** Ship the client as a browser extension or desktop
  app, or publish a hash of the client bundle that users can check.
* **Metadata.** Add header encryption (part of the Double Ratchet spec) and a
  sealed-sender scheme so the server does not learn the sender.
* **Persistence.** The relay keeps everything in memory. A small database would
  let it survive restarts.
* **Multi-device and groups.** One device per user, one-to-one chats only.
  Sender keys or MLS (RFC 9420) would be the next step for groups.
* **Prekey rotation schedule.** Rotation is implemented and tested, but the UI
  does not yet rotate the signed prekey on a timer.
* **Formal analysis.** The protocol is close to the analysed Signal design, but
  the variations (separate identity keys, the multi-session policy) are not
  formally verified. A ProVerif or Tamarin model would be a good extension.

## Full write-up and code

The repository has the architecture, how it works, the complete verification and results tables, and a step-by-step guide to running it: [github.com/j3farsale7/ratchet-chat](https://github.com/j3farsale7/ratchet-chat).
