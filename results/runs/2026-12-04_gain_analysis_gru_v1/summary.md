# Run 2026-12-04_gain_analysis_gru_v1

- Config: Phase 4: the gain of the GRU of Phase 3 (data v1) on Test-E and with the turn moved
- Git commit: a9bbce761a7ba9f40ede37192ee05b3cf05e1d6b
- Created: 2026-12-04T09:38:24+00:00

The gain K = K0 + dK of the learned filters at every step of 'test_e' (300 runs, T = 2 s, the turn from 120 to 180 s), mean over the runs. Each block of K (its position rows and its velocity rows) is written in the frame of the target: along its true velocity and across it, to its left. K0 is the settled gain of the Kalman filter with the best q, the same in every direction. A group is the mean over its methods, with their range shaded. Windows: before the turn (60, 120] s, in it (120, 180] s, after it (180, 270] s. The tables are means over the windows; tables/gains.csv has every step. The y axes hold the steps after the burn-in: the first steps, where the gain falls from its start, run off them.

![The gain over time](figures/gain_over_time.png)

Position gain, mean over each window:

| Method | along, before | along, in turn | along, after | cross, before | cross, in turn | cross, after |
|---|---|---|---|---|---|---|
| K0 | 0.4550 | 0.4550 | 0.4550 | 0.4550 | 0.4550 | 0.4550 |
| GRU v1 (3 seeds) | 0.0990 | 0.1293 | 0.0749 | 0.2089 | 0.2682 | 0.3126 |
| GRU v1, seed 1 | 0.1029 | 0.1291 | 0.0763 | 0.2164 | 0.2700 | 0.3032 |
| GRU v1, seed 2 | 0.0986 | 0.1212 | 0.0723 | 0.2008 | 0.2543 | 0.3500 |
| GRU v1, seed 3 | 0.0956 | 0.1375 | 0.0761 | 0.2094 | 0.2803 | 0.2847 |

Velocity gain (1/s), mean over each window:

| Method | along, before | along, in turn | along, after | cross, before | cross, in turn | cross, after |
|---|---|---|---|---|---|---|
| K0 | 0.0685 | 0.0685 | 0.0685 | 0.0685 | 0.0685 | 0.0685 |
| GRU v1 (3 seeds) | 0.0030 | 0.0076 | 0.0017 | 0.0103 | 0.0300 | 0.0210 |
| GRU v1, seed 1 | 0.0031 | 0.0076 | 0.0014 | 0.0120 | 0.0285 | 0.0201 |
| GRU v1, seed 2 | 0.0027 | 0.0071 | 0.0018 | 0.0093 | 0.0283 | 0.0243 |
| GRU v1, seed 3 | 0.0031 | 0.0081 | 0.0019 | 0.0097 | 0.0333 | 0.0187 |

The couplings: an innovation along the track moving the estimate across it, and the reverse (tables/gain_windows.csv).

![The couplings](figures/gain_couplings.png)

With the turn moved (the scenario of the turn-start sweep, the steps after its burn-in): the velocity gain across the track, mean before the turn and in it (1/s).

![The gain with the turn moved](figures/gain_by_turn_start.png)

| Method | turn at 40 s | turn at 60 s | turn at 80 s | turn at 100 s | turn at 120 s | turn at 140 s |
|---|---|---|---|---|---|---|
| K0 | 0.0685 -> 0.0685 | 0.0685 -> 0.0685 | 0.0685 -> 0.0685 | 0.0685 -> 0.0685 | 0.0685 -> 0.0685 | 0.0685 -> 0.0685 |
| GRU v1 (3 seeds) | 0.0127 -> 0.0416 | 0.0148 -> 0.0393 | 0.0170 -> 0.0326 | 0.0145 -> 0.0312 | 0.0123 -> 0.0304 | 0.0107 -> 0.0296 |
| GRU v1, seed 1 | 0.0135 -> 0.0422 | 0.0157 -> 0.0401 | 0.0183 -> 0.0331 | 0.0160 -> 0.0309 | 0.0137 -> 0.0291 | 0.0120 -> 0.0277 |
| GRU v1, seed 2 | 0.0123 -> 0.0400 | 0.0148 -> 0.0382 | 0.0164 -> 0.0309 | 0.0138 -> 0.0290 | 0.0116 -> 0.0285 | 0.0100 -> 0.0284 |
| GRU v1, seed 3 | 0.0123 -> 0.0425 | 0.0140 -> 0.0397 | 0.0163 -> 0.0339 | 0.0137 -> 0.0338 | 0.0115 -> 0.0337 | 0.0100 -> 0.0329 |
