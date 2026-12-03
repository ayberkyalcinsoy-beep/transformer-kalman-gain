# Run 2026-12-03_baselines_2

- Config: Phase 2: classical methods with tuned settings, on validation and Test-E
- Git commit: 03d11db248a246e045ec472356290db88b852bda
- Created: 2026-12-03T07:34:44+00:00

## validation

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1485 [1451, 1517] | 806 [778, 835] | 1481 [1445, 1513] | 2052 [2009, 2092] | 25 |
| KF, high q | 260 [257, 263] | 189 [188, 191] | 318 [314, 323] | 251 [247, 254] | 24 |
| KF, best q | 234 [233, 235] | 216 [215, 217] | 255 [253, 257] | 227 [225, 229] | 23 |
| IMM, 2 CV modes (proposal) | 237 [235, 240] | 162 [160, 164] | 295 [291, 298] | 232 [230, 235] | 102 |
| IMM, CV + CT (3 modes) | 194 [192, 195] | 161 [160, 163] | 216 [214, 218] | 199 [197, 201] | 155 |
| IMM, CV + CT (5 modes) | 190 [188, 191] | 159 [158, 161] | 212 [210, 214] | 194 [192, 196] | 287 |
| IMM, CV + CT (7 modes) | 188 [187, 189] | 157 [156, 159] | 207 [205, 209] | 197 [195, 199] | 519 |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 1181.10 | 101.70 | 2032.94 | 1425.55 |
| KF, high q | 6.33 | 2.13 | 12.04 | 4.10 |
| KF, best q | 2.96 | 2.15 | 4.13 | 2.42 |
| IMM, 2 CV modes (proposal) | 6.42 | 1.97 | 13.03 | 3.27 |
| IMM, CV + CT (3 modes) | 3.97 | 2.17 | 6.10 | 3.42 |
| IMM, CV + CT (5 modes) | 4.08 | 2.20 | 6.39 | 3.38 |
| IMM, CV + CT (7 modes) | 4.12 | 2.19 | 6.14 | 3.89 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| IMM, CV + CT (7 modes) | KF, low q | -1297 [-1328, -1265] | -649 [-677, -621] | -1274 [-1306, -1239] | -1855 [-1895, -1812] |
| IMM, CV + CT (7 modes) | KF, high q | -72 [-74, -69] | -32 [-33, -31] | -112 [-116, -107] | -53 [-56, -50] |
| IMM, CV + CT (7 modes) | KF, best q | -46 [-47, -45] | -59 [-60, -57] | -48 [-50, -46] | -30 [-31, -28] |
| IMM, CV + CT (7 modes) | IMM, 2 CV modes (proposal) | -49 [-51, -47] | -5 [-6, -4] | -88 [-91, -85] | -35 [-37, -33] |
| IMM, CV + CT (5 modes) | IMM, CV + CT (3 modes) | -4 [-4, -3] | -2 [-2, -2] | -4 [-5, -3] | -5 [-6, -4] |
| IMM, CV + CT (7 modes) | IMM, CV + CT (5 modes) | -2 [-2, -2] | -2 [-2, -2] | -5 [-6, -5] | +3 [+2, +4] |
| KF, best q | KF, high q | -26 [-28, -24] | +27 [+26, +27] | -64 [-67, -61] | -24 [-26, -21] |

n.s.: the interval contains 0, the difference is not significant.

## test_e

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, low q | 932 [929, 936] | 112 [109, 116] | 1226 [1221, 1232] | 1009 [1005, 1014] | 25 | 1777 [1769, 1787] | 60 | 64 [62, 64] |
| KF, high q | 212 [210, 214] | 189 [186, 192] | 254 [249, 259] | 194 [192, 197] | 24 | 279 [275, 296] | 52 | 2 [2, 2] |
| KF, best q | 221 [219, 223] | 218 [215, 221] | 232 [228, 236] | 216 [214, 219] | 30 | 250 [246, 267] | 52 | 2 [2, 2] |
| IMM, 2 CV modes (proposal) | 190 [188, 193] | 139 [136, 143] | 252 [247, 256] | 172 [169, 175] | 107 | 336 [321, 351] | 18 | 2 [2, 2] |
| IMM, CV + CT (3 modes) | 171 [169, 173] | 147 [143, 150] | 205 [201, 209] | 160 [157, 163] | 167 | 265 [252, 280] | 18 | 2 [2, 2] |
| IMM, CV + CT (5 modes) | 170 [168, 172] | 144 [141, 148] | 209 [205, 213] | 158 [155, 160] | 397 | 267 [254, 282] | 18 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 165 [163, 167] | 140 [136, 143] | 198 [194, 202] | 157 [154, 160] | 568 | 262 [251, 277] | 16 | 2 [2, 2] |

Turn from 120 s to 180 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 326.7 m = 1.5 x 217.8 m (RMSE of the reference filter before the turn), 3 steps in a row.

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|---|
| IMM, CV + CT (7 modes) | KF, low q | -767 [-771, -764] | +27 [+25, +30] | -1028 [-1034, -1023] | -852 [-857, -848] |
| IMM, CV + CT (7 modes) | KF, high q | -47 [-48, -45] | -50 [-52, -48] | -56 [-60, -52] | -37 [-39, -35] |
| IMM, CV + CT (7 modes) | KF, best q | -56 [-58, -55] | -78 [-81, -76] | -34 [-37, -31] | -59 [-61, -57] |
| IMM, CV + CT (7 modes) | IMM, 2 CV modes (proposal) | -25 [-27, -24] | +0 [-1, +2] (n.s.) | -54 [-57, -51] | -15 [-17, -13] |
| IMM, CV + CT (5 modes) | IMM, CV + CT (3 modes) | -0 [-1, +1] (n.s.) | -3 [-3, -3] | +4 [+2, +6] | -2 [-4, -1] |
| IMM, CV + CT (7 modes) | IMM, CV + CT (5 modes) | -5 [-6, -4] | -4 [-5, -4] | -11 [-13, -9] | -1 [-2, +0] (n.s.) |
| KF, best q | KF, high q | +10 [+9, +10] | +29 [+28, +29] | -22 [-24, -20] | +22 [+21, +23] |

n.s.: the interval contains 0, the difference is not significant.
