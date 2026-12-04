# Run 2026-12-04_compare_gru_v2

- Config: Phase 4: KalmanNet-style GRU gain trained on data v2 (3 seeds) against the classical filters
- Git commit: ce99333c7e5bba03691f322dead6f87c785e36c5
- Created: 2026-12-04T16:52:07+00:00

## validation

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, best q | 232 [231, 234] | 215 [214, 216] | 255 [252, 257] | 225 [223, 227] | 24 |
| KF, fixed gain K0 | 232 [231, 234] | 215 [214, 216] | 255 [252, 257] | 225 [223, 227] | 3 |
| IMM, CV + CT (7 modes) | 182 [180, 183] | 141 [140, 143] | 208 [206, 209] | 199 [197, 201] | 468 |
| GRU, seed 1 | 167 [166, 169] | 129 [127, 131] | 193 [191, 195] | 182 [180, 184] | 175 |
| GRU, seed 2 | 167 [166, 169] | 129 [127, 131] | 194 [192, 196] | 182 [180, 184] | 175 |
| GRU, seed 3 | 168 [166, 169] | 129 [127, 131] | 194 [192, 196] | 183 [181, 185] | 170 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 167.6 [167.4, 167.8] | 129.0 [128.7, 129.1] | 193.4 [192.8, 193.7] | 182.3 [181.8, 182.8] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, best q | 2.89 | 2.13 | 4.09 | 2.38 |
| IMM, CV + CT (7 modes) | 3.83 | 2.00 | 6.22 | 3.33 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU, seed 1 | KF, best q | -65 [-66, -64] | -86 [-87, -84] | -62 [-65, -59] | -43 [-45, -41] |
| GRU, seed 2 | KF, best q | -65 [-66, -63] | -86 [-88, -84] | -61 [-64, -59] | -43 [-45, -42] |
| GRU, seed 3 | KF, best q | -64 [-66, -63] | -86 [-87, -84] | -61 [-64, -59] | -42 [-44, -41] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -14 [-15, -14] | -12 [-13, -11] | -15 [-16, -14] | -16 [-18, -15] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -14 [-15, -13] | -13 [-14, -12] | -14 [-15, -13] | -17 [-18, -16] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -14 [-15, -13] | -12 [-13, -11] | -14 [-15, -13] | -16 [-17, -15] |
| GRU, seed 1 | KF, fixed gain K0 | -65 [-66, -64] | -86 [-87, -84] | -62 [-65, -59] | -43 [-45, -41] |
| KF, best q | KF, fixed gain K0 | -0 [-0, +0] (n.s.) | -0 [-0, -0] | +0 [-0, +0] (n.s.) | -0 [-0, +0] (n.s.) |

n.s.: the interval contains 0, the difference is not significant.

## test_e

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 223] | 218 [215, 221] | 232 [228, 236] | 216 [214, 219] | 30 | 250 [246, 267] | 52 | 2 [2, 2] |
| KF, fixed gain K0 | 221 [219, 223] | 218 [215, 221] | 232 [228, 236] | 216 [214, 219] | 4 | 250 [246, 267] | 52 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 164 [162, 166] | 122 [119, 126] | 203 [198, 207] | 159 [156, 161] | 466 | 302 [291, 318] | 14 | 2 [2, 2] |
| GRU, seed 1 | 145 [143, 147] | 121 [117, 126] | 181 [177, 185] | 132 [129, 135] | 175 | 279 [266, 293] | 14 | 2 [2, 2] |
| GRU, seed 2 | 147 [144, 149] | 123 [119, 128] | 183 [178, 187] | 134 [131, 137] | 175 | 286 [271, 300] | 14 | 2 [2, 2] |
| GRU, seed 3 | 145 [143, 147] | 122 [118, 126] | 181 [177, 186] | 132 [128, 135] | 176 | 282 [268, 297] | 14 | 2 [2, 2] |

Turn from 120 s to 180 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 326.7 m = 1.5 x 217.8 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 145.7 [145.1, 146.9] | 122.1 [121.4, 123.2] | 181.6 [180.9, 182.7] | 132.6 [131.7, 134.0] | 282.5 [279.3, 285.9] | 2 [2, 2] |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|---|
| GRU, seed 1 | KF, best q | -76 [-78, -74] | -96 [-100, -93] | -51 [-54, -48] | -84 [-87, -81] |
| GRU, seed 2 | KF, best q | -74 [-76, -72] | -95 [-98, -91] | -49 [-53, -46] | -82 [-85, -79] |
| GRU, seed 3 | KF, best q | -76 [-78, -74] | -96 [-100, -92] | -51 [-54, -47] | -84 [-87, -82] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -19 [-20, -17] | -1 [-3, +1] (n.s.) | -22 [-24, -20] | -26 [-29, -24] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -17 [-18, -16] | +1 [-1, +3] (n.s.) | -20 [-22, -18] | -25 [-27, -22] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -19 [-20, -17] | -1 [-3, +2] (n.s.) | -22 [-23, -20] | -27 [-29, -25] |
| GRU, seed 1 | KF, fixed gain K0 | -76 [-78, -74] | -96 [-100, -93] | -51 [-54, -48] | -84 [-87, -81] |
| KF, best q | KF, fixed gain K0 | +0 [-0, +0] (n.s.) | +0 [-0, +0] (n.s.) | -0 [-0, +0] (n.s.) | +0 [+0, +0] |

n.s.: the interval contains 0, the difference is not significant.
