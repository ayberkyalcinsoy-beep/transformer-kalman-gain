# Run 2026-12-06_compare_transformer_v2

- Config: Phase 4: transformer gain trained on data v2 (3 seeds) against the GRU gain and the classical filters
- Git commit: 55c1c12a534eb731608e18e1bf1b8d1fa7973e26
- Created: 2026-12-05T21:19:39+00:00

## validation

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, best q | 232 [231, 234] | 215 [214, 216] | 255 [252, 257] | 225 [223, 227] | 27 |
| IMM, CV + CT (7 modes) | 182 [180, 183] | 141 [140, 143] | 208 [206, 209] | 199 [197, 201] | 530 |
| GRU, seed 1 | 167 [166, 169] | 129 [127, 131] | 193 [191, 195] | 182 [180, 184] | 254 |
| GRU, seed 2 | 167 [166, 169] | 129 [127, 131] | 194 [192, 196] | 182 [180, 184] | 214 |
| GRU, seed 3 | 168 [166, 169] | 129 [127, 131] | 194 [192, 196] | 183 [181, 185] | 264 |
| Transformer, seed 1 | 169 [168, 171] | 132 [130, 134] | 195 [193, 196] | 184 [182, 186] | 544 |
| Transformer, seed 2 | 168 [167, 170] | 131 [129, 133] | 193 [191, 195] | 183 [180, 185] | 600 |
| Transformer, seed 3 | 170 [168, 171] | 132 [130, 134] | 196 [194, 198] | 183 [181, 186] | 542 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 167.6 [167.4, 167.8] | 129.0 [128.7, 129.1] | 193.4 [192.8, 193.7] | 182.3 [181.8, 182.8] |
| Transformer (3 seeds) | 3 | 169.1 [168.2, 169.7] | 131.5 [131.2, 131.7] | 194.5 [193.2, 195.8] | 183.2 [182.5, 183.7] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, best q | 2.89 | 2.13 | 4.09 | 2.38 |
| IMM, CV + CT (7 modes) | 3.83 | 2.00 | 6.22 | 3.33 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | KF, best q | -63 [-64, -62] | -83 [-85, -82] | -60 [-63, -58] | -41 [-43, -40] |
| Transformer, seed 2 | KF, best q | -64 [-65, -63] | -84 [-85, -82] | -62 [-64, -59] | -43 [-44, -41] |
| Transformer, seed 3 | KF, best q | -63 [-64, -61] | -83 [-85, -81] | -59 [-61, -57] | -42 [-43, -40] |
| Transformer, seed 1 | IMM, CV + CT (7 modes) | -12 [-13, -12] | -10 [-11, -9] | -13 [-14, -12] | -15 [-16, -14] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | -13 [-14, -13] | -10 [-11, -9] | -14 [-16, -13] | -16 [-17, -15] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | -12 [-13, -11] | -10 [-11, -9] | -12 [-13, -11] | -15 [-16, -14] |
| Transformer, seed 1 | GRU, seed 1 | +2 [+1, +2] | +3 [+2, +4] | +2 [+1, +2] | +1 [+1, +2] |
| Transformer, seed 2 | GRU, seed 2 | +1 [+0, +1] | +2 [+2, +3] | -1 [-1, +0] (n.s.) | +1 [-0, +2] (n.s.) |
| Transformer, seed 3 | GRU, seed 3 | +2 [+1, +2] | +3 [+2, +3] | +2 [+1, +3] | +1 [-0, +2] (n.s.) |

n.s.: the interval contains 0, the difference is not significant.

## test_e

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 223] | 218 [215, 221] | 232 [228, 236] | 216 [214, 219] | 77 | 250 [246, 267] | 52 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 164 [162, 166] | 122 [119, 126] | 203 [198, 207] | 159 [156, 161] | 491 | 302 [291, 318] | 14 | 2 [2, 2] |
| GRU, seed 1 | 145 [143, 147] | 121 [117, 126] | 181 [177, 185] | 132 [129, 135] | 338 | 279 [266, 293] | 14 | 2 [2, 2] |
| GRU, seed 2 | 147 [144, 149] | 123 [119, 128] | 183 [178, 187] | 134 [131, 137] | 211 | 286 [271, 300] | 14 | 2 [2, 2] |
| GRU, seed 3 | 145 [143, 147] | 122 [118, 126] | 181 [177, 186] | 132 [128, 135] | 252 | 282 [268, 297] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 149 [146, 151] | 123 [118, 128] | 183 [179, 187] | 138 [135, 141] | 547 | 283 [269, 297] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 148 [145, 150] | 122 [117, 126] | 182 [177, 186] | 138 [135, 141] | 482 | 278 [264, 292] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 149 [147, 151] | 123 [119, 128] | 183 [179, 187] | 139 [136, 142] | 569 | 277 [262, 291] | 14 | 2 [2, 2] |

Turn from 120 s to 180 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 326.7 m = 1.5 x 217.8 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 145.7 [145.1, 146.9] | 122.1 [121.4, 123.2] | 181.6 [180.9, 182.7] | 132.6 [131.7, 134.0] | 282.5 [279.3, 285.9] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 148.4 [147.6, 149.0] | 122.7 [121.7, 123.3] | 182.6 [181.6, 183.1] | 138.2 [137.6, 139.2] | 279.2 [276.8, 283.0] | 2 [2, 2] |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | KF, best q | -73 [-75, -71] | -95 [-99, -91] | -49 [-52, -46] | -78 [-81, -75] |
| Transformer, seed 2 | KF, best q | -74 [-75, -72] | -96 [-100, -92] | -50 [-53, -47] | -78 [-81, -76] |
| Transformer, seed 3 | KF, best q | -72 [-74, -70] | -95 [-99, -91] | -49 [-52, -46] | -77 [-79, -74] |
| Transformer, seed 1 | IMM, CV + CT (7 modes) | -15 [-16, -14] | +1 [-2, +3] (n.s.) | -20 [-21, -18] | -21 [-23, -19] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | -16 [-17, -15] | -1 [-3, +1] (n.s.) | -21 [-23, -19] | -21 [-23, -19] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | -15 [-16, -13] | +1 [-1, +3] (n.s.) | -20 [-21, -18] | -19 [-21, -17] |
| Transformer, seed 1 | GRU, seed 1 | +3 [+2, +5] | +2 [-0, +4] (n.s.) | +2 [+1, +4] | +6 [+4, +8] |
| Transformer, seed 2 | GRU, seed 2 | +1 [-0, +2] (n.s.) | -1 [-3, +0] (n.s.) | -1 [-2, +0] (n.s.) | +4 [+2, +5] |
| Transformer, seed 3 | GRU, seed 3 | +4 [+3, +5] | +1 [-0, +3] (n.s.) | +2 [+1, +3] | +8 [+6, +10] |

n.s.: the interval contains 0, the difference is not significant.
