# Run 2026-12-06_gain_analysis_v2

- Config: Phase 4: the gain of the transformer and the GRU of data v2 on Test-E and with the turn moved, and the transformer's attention
- Git commit: 55c1c12a534eb731608e18e1bf1b8d1fa7973e26
- Created: 2026-12-05T21:18:55+00:00

The gain K = K0 + dK of the learned filters at every step of 'test_e' (300 runs, T = 2 s, the turn from 120 to 180 s), mean over the runs. Each block of K (its position rows and its velocity rows) is written in the frame of the target: along its true velocity and across it, to its left. K0 is the settled gain of the Kalman filter with the best q, the same in every direction. A group is the mean over its methods, with their range shaded. Windows: before the turn (60, 120] s, in it (120, 180] s, after it (180, 270] s. The tables are means over the windows; tables/gains.csv has every step. The y axes hold the steps after the burn-in: the first steps, where the gain falls from its start, run off them.

![The gain over time](figures/gain_over_time.png)

Position gain, mean over each window:

| Method | along, before | along, in turn | along, after | cross, before | cross, in turn | cross, after |
|---|---|---|---|---|---|---|
| K0 | 0.4550 | 0.4550 | 0.4550 | 0.4550 | 0.4550 | 0.4550 |
| GRU (3 seeds) | 0.0871 | 0.1218 | 0.0693 | 0.1909 | 0.3303 | 0.2544 |
| Transformer (3 seeds) | 0.0829 | 0.1377 | 0.0867 | 0.1897 | 0.3445 | 0.2725 |
| GRU, seed 1 | 0.0875 | 0.1217 | 0.0646 | 0.1900 | 0.3226 | 0.2526 |
| GRU, seed 2 | 0.0872 | 0.1197 | 0.0759 | 0.1918 | 0.3311 | 0.2621 |
| GRU, seed 3 | 0.0867 | 0.1240 | 0.0675 | 0.1908 | 0.3371 | 0.2484 |
| Transformer, seed 1 | 0.0808 | 0.1391 | 0.0851 | 0.1866 | 0.3462 | 0.2753 |
| Transformer, seed 2 | 0.0842 | 0.1382 | 0.0816 | 0.1955 | 0.3507 | 0.2728 |
| Transformer, seed 3 | 0.0837 | 0.1360 | 0.0934 | 0.1869 | 0.3365 | 0.2694 |

Velocity gain (1/s), mean over each window:

| Method | along, before | along, in turn | along, after | cross, before | cross, in turn | cross, after |
|---|---|---|---|---|---|---|
| K0 | 0.0685 | 0.0685 | 0.0685 | 0.0685 | 0.0685 | 0.0685 |
| GRU (3 seeds) | 0.0020 | 0.0073 | 0.0015 | 0.0042 | 0.0397 | 0.0137 |
| Transformer (3 seeds) | 0.0017 | 0.0069 | 0.0021 | 0.0059 | 0.0377 | 0.0162 |
| GRU, seed 1 | 0.0018 | 0.0070 | 0.0012 | 0.0040 | 0.0385 | 0.0137 |
| GRU, seed 2 | 0.0021 | 0.0066 | 0.0023 | 0.0045 | 0.0426 | 0.0142 |
| GRU, seed 3 | 0.0020 | 0.0083 | 0.0011 | 0.0040 | 0.0380 | 0.0131 |
| Transformer, seed 1 | 0.0016 | 0.0074 | 0.0020 | 0.0070 | 0.0376 | 0.0180 |
| Transformer, seed 2 | 0.0018 | 0.0072 | 0.0019 | 0.0053 | 0.0380 | 0.0153 |
| Transformer, seed 3 | 0.0017 | 0.0060 | 0.0023 | 0.0053 | 0.0373 | 0.0155 |

The couplings: an innovation along the track moving the estimate across it, and the reverse (tables/gain_windows.csv).

![The couplings](figures/gain_couplings.png)

The attention of the transformer gains: the weight with which the newest step reads the step of every age in its window (age 0: the step itself), mean over the runs and the heads. The figure shows the last layer; the tables have every layer.

![The attention](figures/attention.png)

| Method | Layer | Mean age read, before (steps) | in turn | after | Weight of the step itself, before | in turn | after |
|---|---|---|---|---|---|---|---|
| Transformer, seed 1 | 1 | 7.96 | 6.68 | 7.47 | 0.094 | 0.117 | 0.096 |
| Transformer, seed 1 | 2 | 8.11 | 8.00 | 7.96 | 0.035 | 0.144 | 0.067 |
| Transformer, seed 2 | 1 | 8.92 | 6.79 | 7.28 | 0.084 | 0.129 | 0.096 |
| Transformer, seed 2 | 2 | 13.96 | 9.73 | 13.46 | 0.044 | 0.207 | 0.073 |
| Transformer, seed 3 | 1 | 7.58 | 6.03 | 6.13 | 0.096 | 0.127 | 0.115 |
| Transformer, seed 3 | 2 | 11.93 | 7.87 | 8.78 | 0.037 | 0.205 | 0.080 |

With the turn moved (the scenario of the turn-start sweep, the steps after its burn-in): the velocity gain across the track, mean before the turn and in it (1/s).

![The gain with the turn moved](figures/gain_by_turn_start.png)

| Method | turn at 40 s | turn at 60 s | turn at 80 s | turn at 100 s | turn at 120 s | turn at 140 s |
|---|---|---|---|---|---|---|
| K0 | 0.0685 -> 0.0685 | 0.0685 -> 0.0685 | 0.0685 -> 0.0685 | 0.0685 -> 0.0685 | 0.0685 -> 0.0685 | 0.0685 -> 0.0685 |
| GRU (3 seeds) | 0.0209 -> 0.0395 | 0.0151 -> 0.0394 | 0.0121 -> 0.0394 | 0.0101 -> 0.0393 | 0.0088 -> 0.0396 | 0.0079 -> 0.0399 |
| Transformer (3 seeds) | 0.0221 -> 0.0384 | 0.0163 -> 0.0373 | 0.0134 -> 0.0369 | 0.0115 -> 0.0371 | 0.0102 -> 0.0371 | 0.0094 -> 0.0372 |
| GRU, seed 1 | 0.0222 -> 0.0389 | 0.0163 -> 0.0384 | 0.0129 -> 0.0382 | 0.0108 -> 0.0379 | 0.0092 -> 0.0384 | 0.0082 -> 0.0385 |
| GRU, seed 2 | 0.0191 -> 0.0414 | 0.0139 -> 0.0418 | 0.0112 -> 0.0421 | 0.0095 -> 0.0420 | 0.0084 -> 0.0423 | 0.0076 -> 0.0427 |
| GRU, seed 3 | 0.0212 -> 0.0382 | 0.0152 -> 0.0379 | 0.0121 -> 0.0379 | 0.0101 -> 0.0379 | 0.0087 -> 0.0381 | 0.0078 -> 0.0384 |
| Transformer, seed 1 | 0.0232 -> 0.0378 | 0.0172 -> 0.0372 | 0.0143 -> 0.0369 | 0.0125 -> 0.0371 | 0.0113 -> 0.0371 | 0.0104 -> 0.0374 |
| Transformer, seed 2 | 0.0210 -> 0.0379 | 0.0154 -> 0.0375 | 0.0125 -> 0.0370 | 0.0107 -> 0.0373 | 0.0095 -> 0.0374 | 0.0087 -> 0.0373 |
| Transformer, seed 3 | 0.0222 -> 0.0396 | 0.0164 -> 0.0371 | 0.0133 -> 0.0367 | 0.0113 -> 0.0368 | 0.0099 -> 0.0367 | 0.0090 -> 0.0368 |
