## The question behind it

I wanted to understand what a random forest actually learns when it looks for suspicious network traffic. I wrote my own in NumPy and checked its trees against scikit-learn. Then I replayed traffic from a public dataset through the model and built a dashboard to watch its decisions one flow at a time.

The part that made me stop and look closer was how much the results changed on unfamiliar traffic. The detector caught almost all attacks in the held-out split of the training dataset, but it missed many more on the separate test set, which included attack types it had never seen. The dashboard let me adjust the alert threshold and see the trade-off between missed detections and false alarms.

## Overview

A machine learning intrusion detection system for network traffic, trained on the
public NSL-KDD data set. The detector is a random forest that I wrote from scratch in
NumPy (CART trees, bootstrap sampling, random feature subsets). Its trees are checked
node by node against scikit-learn, which serves as an independent reference model. A
small Python server replays the test traffic through the model one flow at a time and
streams the verdicts to a browser dashboard with live charts, an alert feed and an
adjustable alert threshold.

## Headline results

Attack versus normal at the default threshold of 0.5, 100-tree forest
(full tables in [results/results.md](https://github.com/j3farsale7/network-intrusion-detection/blob/main/results/results.md)):

| Test set | Flows | Accuracy | Detection rate | False alarm rate | Precision | ROC AUC |
|---|---:|---:|---:|---:|---:|---:|
| 20% hold-out of KDDTrain+ | 25195 | 99.90% | 99.83% | 0.03% | 99.97% | 0.9999 |
| KDDTest+ | 22544 | 78.61% | 64.47% | 2.71% | 96.92% | 0.9587 |
| KDDTest-21 (hard subset) | 11850 | 59.32% | 52.99% | 12.17% | 95.15% | 0.8156 |

* The from-scratch tree matches scikit-learn node by node on 300 random problems. Where
  the two pick different splits, the test proves that the two splits score exactly the
  same.
* 20 bugs were planted on purpose, one at a time, and the test suite caught all 20
  ([results/mutation.md](https://github.com/j3farsale7/network-intrusion-detection/blob/main/results/mutation.md)).
* At a threshold of 0.3 the same model catches 74.3% of KDDTest+ attacks with a 3.3%
  false alarm rate (see the trade-off table below).
* The gap between 99.8% and 64.5% detection is the main finding. KDDTest+ contains 17
  attack types that never appear in training, and only 33.7% of those flows are
  detected, against 77.2% for attack types the model has seen.

## Design decisions and trade-offs

| Decision | Why | Cost |
|---|---|---|
| Write the tree and forest from scratch | Shows the algorithm, not a library call, and gives full control over split rules and serialisation | 14 to 28 times slower to train than scikit-learn's compiled code (table below) |
| Follow scikit-learn's split rules exactly | Makes an independent, widely used implementation usable as a node-by-node reference model | Inherits its conventions (midpoint thresholds, 1e-7 equality tolerance) |
| Random forest rather than a neural network | Strong on tabular data, needs no feature scaling, gives probabilities and feature importances, trains in about 90 s on a laptop | Larger model (63,170 nodes) and slower per-flow scoring than a linear model |
| Report the hold-out, KDDTest+ and KDDTest-21 side by side | A random split of the training file hides the hard part of this problem: new attack types | Headline numbers look worse than the 99% often quoted |
| Default threshold 0.5, chosen before seeing test data | Keeps the test set honest | Not the best operating point; the slider and trade-off table show the alternatives |
| Standard library HTTP server and Server-Sent Events | No web framework to install; SSE is one-way, which is all a feed needs, and browsers reconnect on their own | One thread per viewer; fine for a demo, not for many users |
| Plain JavaScript and SVG in the dashboard | No build step, loads from any static host, easy to read | More hand-written chart code than a charting library |
| Static replay mode | The dashboard can be hosted for free on GitHub Pages | Replay scores are computed in advance, not live |

## Limitations and future work

* **NSL-KDD is old.** The traffic was generated in 1998 and lacks modern protocols,
  encryption and attack styles. It is still the standard benchmark for comparing methods
  on the novel-attack problem, which is why it is used here. Moving to CIC-IDS2017 or
  UNSW-NB15 (flow features from real packet captures) is the obvious next step.
* **No packet capture.** The server replays labelled records rather than sniffing live
  traffic. A front end that turns packets into the same features (for example with
  Zeek, inside a Mininet network running real attacks) would close that loop.
* **Novel attacks.** A supervised classifier only recognises what it has seen. An anomaly
  detector trained on normal traffic only (isolation forest or an autoencoder), combined
  with the forest, should raise detection of new attack types.
* **r2l and u2r.** These classes are rare and look normal at the connection level. Class
  weights or cost-sensitive training would trade some false alarms for more of them.
* **Speed.** Training is 14 to 28 times slower than compiled code, and forest scoring 16 times slower.
  Precomputing sort orders per feature, or histogram-based splits, would close much of
  the gap.
* **Server scale.** One thread per viewer and no authentication; fine for a local demo.

## Full write-up and code

The repository has the architecture, how it works, the complete verification and results tables, and a step-by-step guide to running it: [github.com/j3farsale7/network-intrusion-detection](https://github.com/j3farsale7/network-intrusion-detection).
