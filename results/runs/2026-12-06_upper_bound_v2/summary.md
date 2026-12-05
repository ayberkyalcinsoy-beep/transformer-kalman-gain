# Run 2026-12-06_upper_bound_v2

- Config: Phase 5: the process noise of the upper-bound reference (known maneuvers), searched on validation of data v2
- Git commit: 426b9f97a953cada3034a20a9927eeaec564e053
- Created: 2026-12-05T23:35:02+00:00

## validation

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| Known maneuvers, accel std 0 | 92 [91, 93] | 95 [93, 97] | 90 [88, 92] | 89 [87, 91] | 38 |
| Known maneuvers, accel std 0.003 | 92 [91, 93] | 95 [93, 97] | 90 [88, 92] | 89 [87, 91] | 32 |
| Known maneuvers, accel std 0.01 | 92 [91, 93] | 95 [93, 97] | 90 [88, 92] | 89 [87, 91] | 35 |
| Known maneuvers, accel std 0.03 | 92 [91, 93] | 95 [93, 97] | 90 [88, 92] | 89 [87, 91] | 36 |
| Known maneuvers, accel std 0.1 | 94 [93, 95] | 98 [96, 100] | 92 [90, 94] | 92 [90, 93] | 41 |
| Known maneuvers, accel std 0.3 | 105 [104, 106] | 108 [107, 110] | 102 [100, 104] | 102 [100, 104] | 45 |
| Known maneuvers, accel std 1 | 129 [128, 129] | 130 [129, 132] | 127 [126, 128] | 128 [126, 129] | 63 |
| KF, best q | 232 [231, 234] | 215 [214, 216] | 255 [252, 257] | 225 [223, 227] | 79 |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| Known maneuvers, accel std 0 | 4.00 | 4.01 | 3.99 | 3.99 |
| Known maneuvers, accel std 0.003 | 3.97 | 3.98 | 3.97 | 3.97 |
| Known maneuvers, accel std 0.01 | 3.80 | 3.80 | 3.80 | 3.79 |
| Known maneuvers, accel std 0.03 | 3.29 | 3.26 | 3.31 | 3.30 |
| Known maneuvers, accel std 0.1 | 2.65 | 2.62 | 2.68 | 2.66 |
| Known maneuvers, accel std 0.3 | 2.30 | 2.28 | 2.34 | 2.30 |
| Known maneuvers, accel std 1 | 2.13 | 2.11 | 2.17 | 2.11 |
| KF, best q | 2.89 | 2.13 | 4.09 | 2.38 |
