## Overview

A complete digital baseband link, written from scratch in JavaScript, that runs live in the browser: a transmitter (BPSK to 64-QAM, single carrier or OFDM), a channel with the impairments a real radio sees, and a receiver that has to find the burst and recover timing, carrier frequency, phase and the channel response on its own. Constellations, spectra, eye diagrams, synchronisation traces and BER curves are computed from each simulated burst while you move the sliders.

The DSP is checked against an independent NumPy reference model, against exact theoretical BER, by randomised impairment testing, and by injecting 26 deliberate bugs to prove the tests catch them.

## Headline results

All numbers below come from `make test`, `make crosscheck`, `make mutation` and `make figures` (stored in `docs/results.json`).

| What | Result |
|---|---|
| Agreement with the independent NumPy model | 213/213 checks pass: 24 random links (all modulations, both waveforms, all channels) give bit-identical decisions, symbols agree to 4e-13, theory agrees to 1e-7 relative |
| Ideal receivers vs exact AWGN theory | measured BER / theory between 0.977 and 1.020 for all 10 waveform and modulation pairs (about 3000 errors each) |
| Implementation loss of the blind receivers at BER 1e-3 | single carrier 0.01 to 0.46 dB, OFDM 0.24 to 1.21 dB |
| Carrier frequency estimate at Es/N0 = 20 dB | single carrier 88 Hz RMS (analysis: 88 Hz), OFDM 749 Hz RMS (analysis: 692 Hz) |
| Randomised impairment test | 400 bursts with random CFO, phase, timing, clock error, phase noise and multipath: no lost bursts, robust modulations error free |
| Bug injection | 26/26 injected bugs caught (22/26 by the JavaScript tests alone, the other 4 only by the NumPy reference) |
| OFDM channel estimate smoothing | 3.4 dB lower estimation error (-16.0 dB to -19.4 dB MSE, indoor channel, Eb/N0 10 dB) |

## Design decisions and trade-offs

- **Plain JavaScript, no framework, no build step.** The whole lab is static files, so it deploys to GitHub Pages as is and runs offline. The cost is writing the FFT, linear solver and plotting by hand, which also keeps every numerical step visible and testable.
- **One DSP library for app, tests and figures.** The web app does not have a separate "demo" code path: the figures in this README, the tests and the live plots all call `runLink`.
- **Exact theory instead of approximations.** Nearest-neighbour BER formulas are off by several percent at low SNR, which would hide a 0.1 dB calibration error. Using exact expressions lets the ideal-receiver test hold the measured BER to within statistical error.
- **Ideal and blind receivers side by side.** The ideal receiver (known timing and phase, AWGN only) checks the mapper, pulse shaping and noise calibration in isolation; the blind receiver's distance from it is the implementation loss of the synchronisation, which is then measured rather than guessed.
- **Fractionally spaced equaliser.** In development tests (64-QAM, indoor profile, 40 dB), a 9-tap symbol-spaced equaliser reached about 20 dB MER while a T/2 equaliser with 15 to 21 taps reached 27 to 29 dB. The T/2 structure does not depend on the sampling phase, which matters because the timing loop settles wherever the multipath puts the energy peak.
- **RRC span of 12 symbols.** With an 8-symbol span the truncated pulse leaves -36 dB of residual ISI, which made 64-QAM BER 15 % worse than theory even with ideal sync. Twelve symbols gives -50 dB and brings the ratio to 1.01.
- **Decision-directed phase refinement in OFDM.** With the phase line fitted to the 4 pilots only, OFDM MER at Es/N0 = 10 dB was 1.7 dB below the ideal receiver, mostly from noise in the slope estimate at the band edges. Refining the fit with decisions on all 52 tones brought that to 1.3 dB.
- **Channel smoothing window.** Fitting 24 taps instead of 52 independent values lowers the estimation error by 3.4 dB, at the price of assuming the delay spread fits inside the cyclic prefix.
- **Gardner loop bandwidth (BnT = 0.002 by default).** Wider loops pull in faster but add self-noise: in development tests at 60 dB SNR, 64-QAM MER was 28.7 dB with BnT = 0.004 and 35.1 dB with 0.001. The default is a compromise that still tracks a 200 ppm clock error (20 bursts of 16-QAM at 25 dB and +-200 ppm decode without errors).

## Limitations and future work

- **No channel coding.** BER curves are uncoded, which is why OFDM with dense constellations shows errors in spectral notches. Adding a convolutional code with soft-decision Viterbi decoding (the demapper would need log-likelihood ratios) is the natural next step.
- **Burst mode only.** Each run is one burst; there is no continuous stream, packet header or MAC.
- **Cycle slips in the single-carrier PLL.** With no pilots in the payload, a slip at low SNR corrupts the rest of the burst. Periodic pilot symbols or differential encoding would bound the damage.
- **OFDM channel estimate is static** over the burst. Decision-directed channel tracking or an MMSE estimator would reduce the 1 dB loss and handle time variation (Doppler, which is not modelled).
- **Integer CFO is not estimated in OFDM,** so the acquisition range is +-1 subcarrier. The full Schmidl-Cox method uses the second training symbol to extend it.
- **Synthetic signals only.** A next step is loading recorded IQ files (for example from an RTL-SDR capture or GNU Radio) into the same receiver.
- **Theory overlays assume AWGN.** With multipath the curves are compared against the AWGN bound only; fading-channel theory is not included.

## Full write-up and code

The repository has the architecture, how it works, the complete verification and results tables, and a step-by-step guide to running it: [github.com/j3farsale7/sdr-modulation-lab](https://github.com/j3farsale7/sdr-modulation-lab).
