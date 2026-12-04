# Run 2026-12-04_compare_gru

- Config: Phase 3: KalmanNet-style GRU gain (3 seeds) against the classical filters
- Git commit: 864fb7f36c37fe95e54cd01e569b27e40b0a41b7
- Created: 2026-12-04T05:34:14+00:00

## validation

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, best q | 234 [233, 235] | 216 [215, 217] | 255 [253, 257] | 227 [225, 229] | 24 |
| KF, fixed gain K0 | 234 [233, 235] | 216 [215, 217] | 255 [253, 257] | 227 [225, 229] | 3 |
| IMM, CV + CT (7 modes) | 188 [187, 189] | 157 [156, 159] | 207 [205, 209] | 197 [195, 199] | 467 |
| GRU, seed 1 | 168 [167, 170] | 136 [134, 139] | 191 [189, 193] | 173 [171, 175] | 212 |
| GRU, seed 2 | 168 [167, 170] | 137 [135, 139] | 190 [189, 192] | 174 [172, 176] | 203 |
| GRU, seed 3 | 168 [167, 170] | 137 [135, 139] | 190 [189, 192] | 174 [172, 175] | 217 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 168.4 [168.2, 168.5] | 136.8 [136.3, 137.2] | 190.5 [190.4, 190.7] | 173.4 [173.0, 173.7] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, best q | 2.96 | 2.15 | 4.13 | 2.42 |
| IMM, CV + CT (7 modes) | 4.12 | 2.19 | 6.14 | 3.89 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU, seed 1 | KF, best q | -66 [-67, -64] | -80 [-82, -78] | -64 [-66, -62] | -54 [-56, -52] |
| GRU, seed 2 | KF, best q | -66 [-67, -64] | -79 [-81, -77] | -64 [-66, -63] | -53 [-55, -51] |
| GRU, seed 3 | KF, best q | -66 [-67, -64] | -79 [-81, -77] | -64 [-66, -63] | -53 [-55, -52] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -20 [-21, -19] | -21 [-23, -20] | -16 [-17, -15] | -24 [-26, -23] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -20 [-20, -19] | -20 [-22, -19] | -16 [-17, -15] | -24 [-25, -22] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -20 [-20, -19] | -20 [-22, -19] | -16 [-18, -15] | -24 [-25, -22] |
| GRU, seed 1 | KF, fixed gain K0 | -66 [-67, -65] | -80 [-82, -78] | -64 [-66, -62] | -54 [-56, -52] |
| KF, best q | KF, fixed gain K0 | -0 [-0, -0] | -0 [-0, -0] | -0 [-0, +0] (n.s.) | -0 [-0, +0] (n.s.) |

n.s.: the interval contains 0, the difference is not significant.

## test_e

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 223] | 218 [215, 221] | 232 [228, 236] | 216 [214, 219] | 32 | 250 [246, 267] | 52 | 2 [2, 2] |
| KF, fixed gain K0 | 221 [219, 223] | 218 [215, 221] | 232 [228, 236] | 216 [214, 219] | 3 | 250 [246, 267] | 52 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 165 [163, 167] | 140 [136, 143] | 198 [194, 202] | 157 [154, 160] | 462 | 262 [251, 277] | 16 | 2 [2, 2] |
| GRU, seed 1 | 196 [193, 200] | 135 [131, 140] | 286 [278, 293] | 153 [149, 156] | 210 | 555 [536, 576] | 18 | 2 [2, 2] |
| GRU, seed 2 | 210 [207, 214] | 135 [130, 139] | 307 [300, 314] | 168 [164, 171] | 205 | 611 [594, 628] | 18 | 2 [2, 2] |
| GRU, seed 3 | 184 [181, 187] | 134 [129, 138] | 264 [258, 271] | 143 [140, 146] | 210 | 539 [520, 557] | 18 | 2 [2, 2] |

Turn from 120 s to 180 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 326.7 m = 1.5 x 217.8 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 196.8 [184.0, 210.1] | 134.6 [133.8, 135.4] | 285.8 [264.4, 307.1] | 154.4 [143.1, 167.6] | 568.5 [538.9, 611.3] | 2 [2, 2] |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|---|
| GRU, seed 1 | KF, best q | -25 [-28, -22] | -82 [-87, -78] | +54 [+48, +61] | -63 [-67, -60] |
| GRU, seed 2 | KF, best q | -11 [-14, -8] | -83 [-87, -79] | +75 [+69, +82] | -48 [-52, -45] |
| GRU, seed 3 | KF, best q | -37 [-40, -35] | -84 [-88, -80] | +32 [+27, +38] | -73 [-75, -70] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | +31 [+28, +34] | -4 [-7, -1] | +88 [+82, +94] | -4 [-7, -1] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | +45 [+42, +48] | -5 [-8, -1] | +109 [+103, +116] | +11 [+8, +14] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | +19 [+17, +21] | -6 [-9, -3] | +67 [+62, +72] | -14 [-16, -11] |
| GRU, seed 1 | KF, fixed gain K0 | -25 [-28, -22] | -82 [-87, -78] | +54 [+48, +61] | -63 [-67, -60] |
| KF, best q | KF, fixed gain K0 | +0 [-0, +0] (n.s.) | +0 [-0, +0] (n.s.) | -0 [-0, +0] (n.s.) | +0 [+0, +0] |

n.s.: the interval contains 0, the difference is not significant.
