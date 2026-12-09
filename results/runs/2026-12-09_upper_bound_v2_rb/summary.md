# Run 2026-12-09_upper_bound_v2_rb

- Config: Phase 7: the process noise of the upper-bound reference (known maneuvers), searched on validation of data v2_rb
- Git commit: 53c1be9ec56a630bf3df3bdb8c4b0c56a1d99255
- Created: 2026-12-09T08:03:27+00:00

## validation

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| Known maneuvers, accel std 0 | 81 [79, 83] | 85 [82, 89] | 78 [75, 81] | 78 [75, 81] | 42 |
| Known maneuvers, accel std 0.003 | 81 [79, 83] | 85 [82, 89] | 78 [75, 81] | 78 [75, 81] | 41 |
| Known maneuvers, accel std 0.01 | 81 [79, 83] | 85 [82, 89] | 78 [75, 81] | 78 [75, 81] | 39 |
| Known maneuvers, accel std 0.03 | 81 [79, 84] | 86 [83, 89] | 78 [75, 81] | 78 [75, 81] | 39 |
| Known maneuvers, accel std 0.1 | 84 [82, 87] | 89 [86, 93] | 81 [78, 84] | 81 [78, 84] | 39 |
| Known maneuvers, accel std 0.3 | 95 [92, 97] | 100 [97, 103] | 91 [88, 94] | 91 [88, 93] | 40 |
| Known maneuvers, accel std 1 | 117 [115, 120] | 122 [119, 125] | 115 [112, 117] | 114 [111, 116] | 40 |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| Known maneuvers, accel std 0 | 3.98 | 4.02 | 3.95 | 3.96 |
| Known maneuvers, accel std 0.003 | 3.90 | 3.93 | 3.88 | 3.88 |
| Known maneuvers, accel std 0.01 | 3.56 | 3.57 | 3.56 | 3.55 |
| Known maneuvers, accel std 0.03 | 3.00 | 2.99 | 3.02 | 3.00 |
| Known maneuvers, accel std 0.1 | 2.48 | 2.47 | 2.51 | 2.47 |
| Known maneuvers, accel std 0.3 | 2.22 | 2.21 | 2.25 | 2.19 |
| Known maneuvers, accel std 1 | 2.10 | 2.09 | 2.14 | 2.08 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 13015 | 13072 | 12297 | 11401 |
| Known maneuvers, accel std 0 | 85 [77, 92] | 77 [72, 82] | 75 [70, 80] | 74 [69, 80] |
| Known maneuvers, accel std 0.003 | 85 [77, 92] | 77 [72, 82] | 75 [70, 80] | 74 [69, 80] |
| Known maneuvers, accel std 0.01 | 85 [77, 92] | 77 [72, 82] | 75 [70, 80] | 74 [69, 80] |
| Known maneuvers, accel std 0.03 | 85 [78, 92] | 77 [72, 82] | 75 [70, 80] | 75 [70, 80] |
| Known maneuvers, accel std 0.1 | 88 [81, 95] | 81 [76, 85] | 78 [73, 83] | 77 [72, 82] |
| Known maneuvers, accel std 0.3 | 98 [92, 105] | 92 [87, 96] | 88 [84, 93] | 85 [80, 89] |
| Known maneuvers, accel std 1 | 121 [115, 127] | 116 [112, 121] | 112 [107, 117] | 107 [102, 111] |
