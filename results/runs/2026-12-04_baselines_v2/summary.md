# Run 2026-12-04_baselines_v2

- Config: Phase 4: classical methods tuned on data v2, on validation and Test-E
- Git commit: ae36ffecb9076d4dd6ad969fa540d83c34943422
- Created: 2026-12-04T08:05:03+00:00

## validation

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1357 [1320, 1393] | 582 [562, 602] | 1699 [1653, 1746] | 1667 [1626, 1709] | 24 |
| KF, high q | 257 [253, 261] | 188 [186, 189] | 326 [320, 333] | 239 [236, 242] | 24 |
| KF, best q | 232 [231, 234] | 215 [214, 216] | 255 [252, 257] | 225 [223, 227] | 24 |
| IMM, 2 CV modes (proposal) | 230 [227, 233] | 153 [152, 154] | 295 [291, 300] | 225 [223, 228] | 99 |
| IMM, CV + CT (3 modes) | 189 [188, 191] | 155 [153, 156] | 217 [215, 219] | 196 [194, 199] | 148 |
| IMM, CV + CT (5 modes) | 183 [182, 185] | 141 [140, 143] | 211 [209, 213] | 200 [198, 202] | 292 |
| IMM, CV + CT (7 modes) | 182 [180, 183] | 141 [140, 143] | 208 [206, 209] | 199 [197, 201] | 517 |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 1058.82 | 56.17 | 2214.10 | 1019.55 |
| KF, high q | 6.12 | 2.09 | 12.25 | 3.81 |
| KF, best q | 2.89 | 2.13 | 4.09 | 2.38 |
| IMM, 2 CV modes (proposal) | 5.75 | 1.87 | 11.64 | 3.54 |
| IMM, CV + CT (3 modes) | 3.45 | 2.01 | 5.27 | 3.15 |
| IMM, CV + CT (5 modes) | 3.79 | 1.99 | 6.16 | 3.29 |
| IMM, CV + CT (7 modes) | 3.83 | 2.00 | 6.22 | 3.33 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| IMM, CV + CT (7 modes) | KF, low q | -1175 [-1211, -1139] | -441 [-460, -421] | -1491 [-1538, -1445] | -1469 [-1510, -1427] |
| IMM, CV + CT (7 modes) | KF, high q | -75 [-79, -72] | -46 [-47, -45] | -119 [-125, -113] | -41 [-43, -38] |
| IMM, CV + CT (7 modes) | KF, best q | -51 [-52, -50] | -73 [-75, -72] | -47 [-49, -45] | -26 [-28, -25] |
| IMM, CV + CT (7 modes) | IMM, 2 CV modes (proposal) | -48 [-50, -46] | -11 [-12, -11] | -88 [-91, -84] | -27 [-29, -25] |
| IMM, CV + CT (5 modes) | IMM, CV + CT (3 modes) | -6 [-7, -5] | -14 [-14, -13] | -6 [-8, -5] | +3 [+2, +4] |
| IMM, CV + CT (7 modes) | IMM, CV + CT (5 modes) | -1 [-2, -1] | +0 [+0, +1] | -3 [-4, -3] | -1 [-1, -1] |
| KF, best q | KF, high q | -25 [-27, -22] | +27 [+27, +28] | -72 [-76, -67] | -14 [-16, -12] |

n.s.: the interval contains 0, the difference is not significant.

## test_e

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, low q | 932 [929, 936] | 112 [109, 116] | 1226 [1221, 1232] | 1009 [1005, 1014] | 32 | 1777 [1769, 1787] | 60 | 64 [62, 64] |
| KF, high q | 212 [210, 214] | 189 [186, 192] | 254 [249, 259] | 194 [192, 197] | 23 | 279 [275, 296] | 52 | 2 [2, 2] |
| KF, best q | 221 [219, 223] | 218 [215, 221] | 232 [228, 236] | 216 [214, 219] | 25 | 250 [246, 267] | 52 | 2 [2, 2] |
| IMM, 2 CV modes (proposal) | 190 [188, 193] | 139 [136, 143] | 252 [247, 256] | 172 [169, 175] | 104 | 336 [321, 351] | 18 | 2 [2, 2] |
| IMM, CV + CT (3 modes) | 172 [170, 174] | 148 [144, 151] | 206 [202, 210] | 161 [158, 164] | 156 | 267 [254, 282] | 18 | 2 [2, 2] |
| IMM, CV + CT (5 modes) | 166 [164, 168] | 125 [121, 128] | 208 [204, 213] | 158 [156, 161] | 287 | 301 [288, 316] | 16 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 164 [162, 166] | 122 [119, 126] | 203 [198, 207] | 159 [156, 161] | 465 | 302 [291, 318] | 14 | 2 [2, 2] |

Turn from 120 s to 180 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 326.7 m = 1.5 x 217.8 m (RMSE of the reference filter before the turn), 3 steps in a row.

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|---|
| IMM, CV + CT (7 modes) | KF, low q | -769 [-772, -766] | +10 [+8, +12] | -1023 [-1028, -1018] | -850 [-856, -846] |
| IMM, CV + CT (7 modes) | KF, high q | -48 [-49, -46] | -67 [-69, -64] | -51 [-54, -48] | -35 [-37, -34] |
| IMM, CV + CT (7 modes) | KF, best q | -57 [-59, -56] | -96 [-98, -92] | -29 [-32, -26] | -57 [-59, -56] |
| IMM, CV + CT (7 modes) | IMM, 2 CV modes (proposal) | -27 [-28, -26] | -17 [-18, -15] | -49 [-51, -47] | -13 [-15, -11] |
| IMM, CV + CT (5 modes) | IMM, CV + CT (3 modes) | -6 [-6, -5] | -23 [-24, -22] | +2 [+1, +3] | -3 [-4, -2] |
| IMM, CV + CT (7 modes) | IMM, CV + CT (5 modes) | -2 [-3, -2] | -2 [-3, -2] | -6 [-6, -5] | +0 [-0, +1] (n.s.) |
| KF, best q | KF, high q | +10 [+9, +10] | +29 [+28, +29] | -22 [-24, -20] | +22 [+21, +23] |

n.s.: the interval contains 0, the difference is not significant.
