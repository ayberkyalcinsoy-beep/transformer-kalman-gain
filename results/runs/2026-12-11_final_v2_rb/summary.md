# Run 2026-12-11_final_v2_rb

- Config: Phase 7, main run: classical (EKF), learned and upper bound with range and bearing on Test-A to E of data v2_rb
- Git commit: b9664c23c1f74a0f03dd308c44c4b9072994d7e5
- Created: 2026-12-10T21:53:18+00:00

## test_a

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1226 [1188, 1264] | 614 [576, 651] | 1520 [1470, 1568] | 1495 [1442, 1548] | 35 |
| KF, high q | 247 [240, 254] | 176 [172, 180] | 314 [303, 325] | 238 [230, 246] | 35 |
| KF, best q | 220 [216, 225] | 202 [197, 206] | 244 [238, 251] | 212 [207, 218] | 35 |
| IMM, 2 CV modes (proposal) | 219 [213, 225] | 141 [138, 145] | 283 [275, 292] | 220 [213, 228] | 120 |
| IMM, CV + CT (7 modes) | 154 [150, 157] | 124 [121, 128] | 171 [167, 175] | 172 [167, 177] | 526 |
| Upper bound (known maneuvers) | 82 [80, 85] | 89 [85, 92] | 77 [74, 80] | 80 [76, 83] | 37 |
| GRU, seed 1 | 139 [136, 142] | 115 [112, 120] | 157 [153, 160] | 147 [143, 151] | 361 |
| GRU, seed 2 | 138 [135, 141] | 114 [110, 118] | 157 [153, 160] | 147 [143, 151] | 364 |
| GRU, seed 3 | 138 [135, 142] | 115 [111, 119] | 156 [153, 160] | 147 [143, 151] | 359 |
| Transformer, seed 1 | 140 [137, 143] | 115 [112, 119] | 158 [154, 162] | 149 [145, 154] | 718 |
| Transformer, seed 2 | 140 [137, 143] | 115 [111, 119] | 159 [155, 163] | 149 [144, 153] | 616 |
| Transformer, seed 3 | 141 [137, 144] | 116 [112, 120] | 159 [155, 163] | 150 [145, 154] | 627 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 138.5 [138.4, 138.7] | 114.7 [114.1, 115.4] | 156.6 [156.4, 156.8] | 147.1 [147.0, 147.1] |
| Transformer (3 seeds) | 3 | 140.2 [139.9, 140.6] | 115.6 [115.2, 116.2] | 158.6 [158.2, 158.8] | 149.2 [148.8, 149.7] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 1043.92 | 42.21 | 2282.16 | 933.22 |
| KF, high q | 5.59 | 2.15 | 10.97 | 3.53 |
| KF, best q | 2.83 | 2.19 | 3.88 | 2.37 |
| IMM, 2 CV modes (proposal) | 5.32 | 1.88 | 10.67 | 3.31 |
| IMM, CV + CT (7 modes) | 4.18 | 2.12 | 6.66 | 4.05 |
| Upper bound (known maneuvers) | 4.05 | 4.08 | 4.01 | 4.06 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | -14 [-15, -13] | -9 [-11, -7] | -12 [-15, -10] | -23 [-25, -21] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | -14 [-15, -12] | -9 [-11, -7] | -12 [-14, -10] | -23 [-26, -21] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | -13 [-14, -12] | -8 [-10, -6] | -12 [-14, -10] | -22 [-24, -20] |
| Transformer, seed 1 | GRU, seed 1 | +1 [+0, +2] | -0 [-2, +2] (n.s.) | +2 [+0, +3] | +2 [+0, +4] |
| Transformer, seed 2 | GRU, seed 2 | +2 [+1, +3] | +1 [-1, +3] (n.s.) | +2 [+1, +4] | +2 [+0, +3] |
| Transformer, seed 3 | GRU, seed 3 | +2 [+1, +3] | +2 [+0, +3] | +2 [+1, +4] | +3 [+1, +4] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -15 [-16, -14] | -9 [-11, -7] | -14 [-16, -12] | -25 [-27, -23] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -15 [-17, -14] | -10 [-13, -8] | -14 [-16, -11] | -25 [-27, -23] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -15 [-17, -14] | -10 [-12, -8] | -14 [-16, -12] | -25 [-27, -23] |
| Transformer, seed 1 | KF, best q | -80 [-83, -77] | -87 [-90, -84] | -86 [-91, -81] | -63 [-67, -59] |
| Transformer, seed 2 | KF, best q | -80 [-83, -77] | -87 [-90, -83] | -86 [-90, -81] | -63 [-67, -59] |
| Transformer, seed 3 | KF, best q | -80 [-82, -77] | -86 [-89, -82] | -86 [-90, -81] | -63 [-66, -59] |
| GRU, seed 1 | KF, best q | -81 [-84, -79] | -87 [-90, -83] | -88 [-93, -83] | -65 [-69, -61] |
| GRU, seed 2 | KF, best q | -82 [-85, -79] | -88 [-91, -85] | -88 [-92, -83] | -65 [-69, -61] |
| GRU, seed 3 | KF, best q | -82 [-84, -79] | -87 [-90, -84] | -88 [-93, -83] | -65 [-69, -61] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | better (-13.7 m, -8.9 %) | better (-8.9 m, -7.1 %) | better (-12.0 m, -7.0 %) | better (-22.8 m, -13.2 %) |
| Transformer vs GRU | 3 | worse (+1.7 m, +1.2 %) | indistinguishable (+0.9 m, +0.8 %) | worse (+2.0 m, +1.3 %) | worse (+2.2 m, +1.5 %) |
| GRU vs IMM (7 modes) | 3 | better (-15.3 m, -10.0 %) | better (-9.8 m, -7.9 %) | better (-14.0 m, -8.2 %) | better (-24.9 m, -14.5 %) |
| Transformer vs KF, best q | 3 | better (-80.0 m, -36.3 %) | better (-86.3 m, -42.8 %) | better (-85.8 m, -35.1 %) | better (-63.0 m, -29.7 %) |
| GRU vs KF, best q | 3 | better (-81.7 m, -37.1 %) | better (-87.2 m, -43.2 %) | better (-87.8 m, -35.9 %) | better (-65.1 m, -30.7 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | -730 | -364 | -761 | -968 |
| KF, high q | -19 | 23 | -41 | -19 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | 1 | 53 | -23 | -6 |
| IMM, CV + CT (7 modes) | 48 | 68 | 44 | 30 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | 59 | 76 | 52 | 49 |
| GRU, seed 2 | 59 | 77 | 52 | 49 |
| GRU, seed 3 | 59 | 77 | 52 | 49 |
| Transformer, seed 1 | 58 | 76 | 51 | 48 |
| Transformer, seed 2 | 58 | 76 | 51 | 48 |
| Transformer, seed 3 | 58 | 76 | 51 | 47 |
| GRU (3 seeds) | 59 | 77 | 52 | 49 |
| Transformer (3 seeds) | 58 | 76 | 51 | 48 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 13459 | 11884 | 12015 | 11937 |
| KF, low q | 1211 [1116, 1310] | 1523 [1420, 1624] | 1641 [1557, 1730] | 1694 [1619, 1768] |
| KF, high q | 228 [217, 240] | 279 [264, 295] | 341 [322, 360] | 392 [370, 412] |
| KF, best q | 217 [208, 227] | 231 [221, 241] | 255 [243, 266] | 274 [261, 286] |
| IMM, 2 CV modes (proposal) | 224 [214, 235] | 259 [246, 272] | 304 [288, 320] | 339 [322, 356] |
| IMM, CV + CT (7 modes) | 164 [157, 171] | 172 [165, 179] | 178 [171, 185] | 169 [162, 176] |
| Upper bound (known maneuvers) | 82 [75, 87] | 76 [72, 81] | 75 [70, 82] | 73 [67, 78] |
| GRU, seed 1 | 150 [143, 156] | 153 [147, 159] | 162 [155, 168] | 162 [156, 169] |
| GRU, seed 2 | 148 [142, 153] | 155 [148, 161] | 163 [156, 171] | 162 [156, 169] |
| GRU, seed 3 | 148 [141, 154] | 155 [148, 160] | 161 [154, 168] | 163 [156, 170] |
| Transformer, seed 1 | 152 [145, 158] | 156 [149, 162] | 162 [155, 169] | 164 [157, 171] |
| Transformer, seed 2 | 152 [146, 158] | 158 [152, 165] | 162 [155, 168] | 164 [158, 171] |
| Transformer, seed 3 | 152 [146, 158] | 157 [151, 164] | 163 [156, 170] | 163 [157, 170] |

## test_b

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1377 [1339, 1412] | 773 [727, 816] | 1637 [1601, 1674] | 1723 [1669, 1776] | 35 |
| KF, high q | 340 [330, 350] | 173 [169, 177] | 468 [455, 481] | 333 [320, 345] | 36 |
| KF, best q | 256 [250, 262] | 198 [194, 203] | 318 [309, 327] | 243 [236, 251] | 35 |
| IMM, 2 CV modes (proposal) | 290 [282, 298] | 141 [137, 145] | 401 [389, 412] | 286 [276, 296] | 118 |
| IMM, CV + CT (7 modes) | 422 [404, 439] | 140 [135, 145] | 611 [586, 636] | 404 [385, 424] | 528 |
| Upper bound (known maneuvers) | 79 [77, 82] | 88 [84, 91] | 72 [69, 75] | 73 [70, 77] | 39 |
| GRU, seed 1 | 181 [177, 186] | 123 [118, 127] | 233 [227, 239] | 179 [174, 185] | 362 |
| GRU, seed 2 | 185 [180, 189] | 124 [119, 128] | 237 [231, 243] | 184 [179, 190] | 394 |
| GRU, seed 3 | 180 [175, 184] | 121 [117, 125] | 232 [225, 238] | 177 [172, 182] | 356 |
| Transformer, seed 1 | 186 [181, 190] | 127 [123, 132] | 237 [232, 243] | 183 [177, 189] | 660 |
| Transformer, seed 2 | 186 [181, 191] | 127 [122, 131] | 239 [233, 246] | 182 [176, 188] | 637 |
| Transformer, seed 3 | 184 [179, 189] | 130 [125, 135] | 233 [226, 239] | 182 [177, 188] | 610 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 181.9 [179.8, 184.6] | 122.3 [120.7, 123.6] | 234.0 [231.9, 237.0] | 180.3 [177.1, 184.4] |
| Transformer (3 seeds) | 3 | 185.1 [183.9, 185.9] | 127.9 [126.5, 129.7] | 236.4 [232.6, 239.3] | 182.4 [182.0, 182.9] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 2419.79 | 78.38 | 5380.57 | 2099.05 |
| KF, high q | 15.99 | 2.14 | 37.83 | 7.79 |
| KF, best q | 4.92 | 2.19 | 9.33 | 3.13 |
| IMM, 2 CV modes (proposal) | 11.61 | 1.86 | 27.23 | 5.48 |
| IMM, CV + CT (7 modes) | 72.84 | 2.59 | 178.68 | 38.37 |
| Upper bound (known maneuvers) | 4.08 | 4.03 | 4.13 | 4.08 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | -236 [-251, -222] | -12 [-16, -9] | -373 [-394, -353] | -221 [-240, -203] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | -236 [-250, -221] | -13 [-16, -10] | -371 [-392, -351] | -222 [-240, -204] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | -238 [-252, -223] | -10 [-13, -7] | -378 [-399, -357] | -222 [-240, -204] |
| Transformer, seed 1 | GRU, seed 1 | +4 [+2, +6] | +5 [+2, +7] | +4 [+1, +8] | +3 [+0, +6] |
| Transformer, seed 2 | GRU, seed 2 | +1 [-0, +3] (n.s.) | +3 [+0, +5] | +2 [-0, +5] (n.s.) | -2 [-5, +0] (n.s.) |
| Transformer, seed 3 | GRU, seed 3 | +4 [+2, +6] | +9 [+7, +12] | +1 [-3, +4] (n.s.) | +5 [+2, +8] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -240 [-255, -226] | -17 [-20, -14] | -378 [-398, -357] | -225 [-244, -207] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -237 [-251, -223] | -16 [-20, -13] | -374 [-394, -353] | -220 [-238, -202] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -242 [-256, -227] | -19 [-22, -16] | -379 [-399, -358] | -227 [-245, -209] |
| Transformer, seed 1 | KF, best q | -71 [-74, -67] | -71 [-74, -67] | -80 [-86, -74] | -60 [-66, -55] |
| Transformer, seed 2 | KF, best q | -70 [-74, -66] | -72 [-75, -68] | -78 [-84, -72] | -61 [-67, -56] |
| Transformer, seed 3 | KF, best q | -72 [-76, -69] | -68 [-72, -65] | -85 [-91, -79] | -61 [-66, -56] |
| GRU, seed 1 | KF, best q | -75 [-79, -71] | -75 [-79, -72] | -85 [-91, -78] | -64 [-69, -59] |
| GRU, seed 2 | KF, best q | -72 [-75, -68] | -75 [-78, -71] | -81 [-87, -75] | -59 [-64, -54] |
| GRU, seed 3 | KF, best q | -76 [-80, -73] | -77 [-81, -74] | -86 [-92, -79] | -66 [-71, -61] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | better (-236.5 m, -56.1 %) | better (-11.8 m, -8.5 %) | better (-374.2 m, -61.3 %) | better (-221.7 m, -54.9 %) |
| Transformer vs GRU | 3 | indistinguishable (+3.2 m, +1.7 %) | worse (+5.6 m, +4.6 %) | indistinguishable (+2.5 m, +1.1 %) | indistinguishable (+2.1 m, +1.2 %) |
| GRU vs IMM (7 modes) | 3 | better (-239.6 m, -56.8 %) | better (-17.4 m, -12.4 %) | better (-376.6 m, -61.7 %) | better (-223.7 m, -55.4 %) |
| Transformer vs KF, best q | 3 | better (-71.1 m, -27.8 %) | better (-70.2 m, -35.4 %) | better (-81.3 m, -25.6 %) | better (-60.9 m, -25.0 %) |
| GRU vs KF, best q | 3 | better (-74.3 m, -29.0 %) | better (-75.8 m, -38.3 %) | better (-83.8 m, -26.4 %) | better (-63.0 m, -25.9 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | -633 | -521 | -537 | -870 |
| KF, high q | -47 | 23 | -61 | -53 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | -19 | 52 | -34 | -25 |
| IMM, CV + CT (7 modes) | -93 | 53 | -119 | -95 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | 42 | 68 | 35 | 38 |
| GRU, seed 2 | 40 | 68 | 33 | 35 |
| GRU, seed 3 | 43 | 70 | 35 | 39 |
| Transformer, seed 1 | 40 | 64 | 33 | 36 |
| Transformer, seed 2 | 40 | 65 | 32 | 36 |
| Transformer, seed 3 | 41 | 62 | 35 | 36 |
| GRU (3 seeds) | 42 | 69 | 34 | 37 |
| Transformer (3 seeds) | 40 | 64 | 33 | 36 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 5-6 | 6-7 | 7-8 |
|---|---|---|---|
| steps | 18762 | 16064 | 14210 |
| KF, low q | 1742 [1682, 1802] | 1648 [1593, 1702] | 1474 [1426, 1523] |
| KF, high q | 459 [439, 479] | 479 [460, 496] | 468 [447, 488] |
| KF, best q | 309 [296, 321] | 323 [310, 335] | 323 [308, 338] |
| IMM, 2 CV modes (proposal) | 391 [375, 408] | 410 [394, 426] | 404 [385, 422] |
| IMM, CV + CT (7 modes) | 412 [387, 438] | 615 [581, 645] | 797 [753, 843] |
| Upper bound (known maneuvers) | 72 [67, 76] | 73 [69, 78] | 71 [66, 77] |
| GRU, seed 1 | 182 [176, 188] | 225 [218, 233] | 294 [283, 305] |
| GRU, seed 2 | 188 [181, 195] | 232 [225, 240] | 293 [282, 305] |
| GRU, seed 3 | 183 [176, 190] | 226 [218, 233] | 289 [277, 301] |
| Transformer, seed 1 | 192 [185, 198] | 235 [228, 243] | 289 [279, 299] |
| Transformer, seed 2 | 192 [185, 198] | 233 [225, 241] | 297 [286, 307] |
| Transformer, seed 3 | 191 [185, 199] | 231 [223, 240] | 279 [268, 289] |

## test_c_half

500 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1249 [1192, 1308] | 624 [573, 675] | 1550 [1480, 1620] | 1537 [1453, 1622] | 34 |
| KF, high q | 200 [189, 210] | 88 [85, 90] | 286 [271, 302] | 187 [177, 198] | 34 |
| KF, best q | 137 [132, 143] | 100 [97, 103] | 178 [169, 186] | 127 [122, 132] | 34 |
| IMM, 2 CV modes (proposal) | 175 [166, 183] | 67 [64, 69] | 253 [241, 266] | 166 [158, 175] | 117 |
| IMM, CV + CT (7 modes) | 101 [97, 104] | 62 [60, 65] | 124 [120, 129] | 115 [111, 120] | 525 |
| Upper bound (known maneuvers) | 41 [40, 43] | 44 [41, 46] | 39 [37, 41] | 40 [38, 42] | 41 |
| GRU, seed 1 | 88 [85, 91] | 65 [60, 69] | 109 [105, 113] | 90 [86, 94] | 358 |
| GRU, seed 2 | 88 [85, 91] | 61 [58, 63] | 110 [106, 114] | 92 [88, 96] | 361 |
| GRU, seed 3 | 87 [84, 90] | 60 [57, 63] | 109 [105, 113] | 89 [86, 93] | 347 |
| Transformer, seed 1 | 89 [86, 92] | 62 [59, 65] | 111 [107, 115] | 93 [89, 98] | 664 |
| Transformer, seed 2 | 90 [87, 93] | 64 [61, 67] | 112 [108, 116] | 95 [91, 99] | 710 |
| Transformer, seed 3 | 90 [87, 93] | 64 [61, 67] | 111 [107, 115] | 93 [89, 97] | 751 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 87.6 [86.7, 88.3] | 61.7 [60.0, 64.6] | 109.5 [109.1, 110.1] | 90.4 [89.3, 91.8] |
| Transformer (3 seeds) | 3 | 89.7 [89.1, 90.4] | 63.3 [62.2, 63.9] | 111.4 [111.0, 111.7] | 93.8 [93.1, 94.9] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 1063.61 | 42.51 | 2402.26 | 914.19 |
| KF, high q | 4.09 | 0.53 | 9.92 | 1.95 |
| KF, best q | 1.21 | 0.54 | 2.35 | 0.75 |
| IMM, 2 CV modes (proposal) | 4.31 | 0.48 | 10.64 | 1.91 |
| IMM, CV + CT (7 modes) | 2.54 | 0.60 | 5.04 | 2.30 |
| Upper bound (known maneuvers) | 4.13 | 4.12 | 4.15 | 4.11 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | -11 [-14, -10] | +0 [-2, +2] (n.s.) | -13 [-17, -10] | -22 [-25, -19] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | -10 [-12, -8] | +2 [-1, +4] (n.s.) | -12 [-16, -9] | -20 [-23, -18] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | -11 [-13, -9] | +2 [-0, +4] (n.s.) | -13 [-16, -10] | -22 [-25, -20] |
| Transformer, seed 1 | GRU, seed 1 | +1 [-1, +2] (n.s.) | -2 [-6, +1] (n.s.) | +2 [+0, +3] | +3 [+1, +5] |
| Transformer, seed 2 | GRU, seed 2 | +2 [+1, +4] | +3 [+1, +5] | +2 [-0, +4] (n.s.) | +3 [+1, +5] |
| Transformer, seed 3 | GRU, seed 3 | +3 [+2, +4] | +4 [+2, +6] | +2 [+1, +4] | +4 [+2, +6] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -12 [-14, -10] | +2 [-1, +7] (n.s.) | -15 [-19, -12] | -25 [-28, -22] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -13 [-14, -11] | -1 [-3, +0] (n.s.) | -14 [-17, -11] | -24 [-26, -21] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -14 [-16, -12] | -2 [-4, -0] | -15 [-18, -12] | -26 [-29, -23] |
| Transformer, seed 1 | KF, best q | -48 [-52, -44] | -38 [-40, -35] | -67 [-73, -60] | -33 [-38, -29] |
| Transformer, seed 2 | KF, best q | -47 [-51, -43] | -36 [-39, -33] | -66 [-73, -59] | -32 [-37, -27] |
| Transformer, seed 3 | KF, best q | -48 [-51, -44] | -36 [-39, -34] | -66 [-73, -60] | -34 [-38, -29] |
| GRU, seed 1 | KF, best q | -49 [-53, -45] | -35 [-39, -32] | -68 [-75, -62] | -37 [-41, -32] |
| GRU, seed 2 | KF, best q | -49 [-53, -46] | -39 [-42, -37] | -67 [-74, -61] | -35 [-40, -31] |
| GRU, seed 3 | KF, best q | -51 [-54, -47] | -40 [-43, -37] | -68 [-75, -62] | -37 [-42, -33] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | better (-10.9 m, -10.8 %) | indistinguishable (+1.2 m, +1.9 %) | better (-12.8 m, -10.3 %) | better (-21.5 m, -18.6 %) |
| Transformer vs GRU | 3 | indistinguishable (+2.1 m, +2.4 %) | indistinguishable (+1.6 m, +2.5 %) | indistinguishable (+1.8 m, +1.7 %) | worse (+3.4 m, +3.7 %) |
| GRU vs IMM (7 modes) | 3 | better (-13.0 m, -12.9 %) | indistinguishable (-0.4 m, -0.6 %) | better (-14.7 m, -11.8 %) | better (-24.8 m, -21.6 %) |
| Transformer vs KF, best q | 3 | better (-47.6 m, -34.7 %) | better (-36.8 m, -36.7 %) | better (-66.2 m, -37.3 %) | better (-33.0 m, -26.0 %) |
| GRU vs KF, best q | 3 | better (-49.7 m, -36.2 %) | better (-38.3 m, -38.3 %) | better (-68.1 m, -38.3 %) | better (-36.3 m, -28.7 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | -1157 | -932 | -990 | -1625 |
| KF, high q | -65 | 22 | -79 | -70 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | -39 | 60 | -55 | -46 |
| IMM, CV + CT (7 modes) | 38 | 68 | 38 | 13 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | 51 | 63 | 49 | 42 |
| GRU, seed 2 | 51 | 70 | 49 | 40 |
| GRU, seed 3 | 53 | 71 | 49 | 43 |
| Transformer, seed 1 | 50 | 67 | 48 | 38 |
| Transformer, seed 2 | 49 | 64 | 47 | 37 |
| Transformer, seed 3 | 50 | 64 | 48 | 39 |
| GRU (3 seeds) | 52 | 68 | 49 | 42 |
| Transformer (3 seeds) | 50 | 65 | 48 | 38 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 6159 | 6156 | 5512 | 6159 |
| KF, low q | 1090 [966, 1216] | 1557 [1428, 1681] | 1810 [1673, 1947] | 1678 [1580, 1775] |
| KF, high q | 167 [152, 181] | 255 [233, 278] | 328 [299, 357] | 361 [332, 389] |
| KF, best q | 125 [117, 134] | 163 [151, 176] | 197 [182, 211] | 214 [198, 230] |
| IMM, 2 CV modes (proposal) | 175 [162, 188] | 233 [215, 250] | 281 [258, 302] | 307 [284, 331] |
| IMM, CV + CT (7 modes) | 113 [105, 121] | 126 [118, 135] | 126 [118, 134] | 132 [122, 141] |
| Upper bound (known maneuvers) | 40 [36, 43] | 39 [36, 43] | 41 [36, 46] | 36 [33, 39] |
| GRU, seed 1 | 103 [95, 110] | 106 [100, 113] | 111 [105, 117] | 117 [109, 124] |
| GRU, seed 2 | 102 [95, 109] | 110 [103, 116] | 111 [106, 117] | 118 [111, 124] |
| GRU, seed 3 | 99 [92, 106] | 107 [101, 113] | 111 [105, 117] | 120 [112, 127] |
| Transformer, seed 1 | 105 [97, 112] | 109 [103, 116] | 113 [106, 119] | 118 [110, 124] |
| Transformer, seed 2 | 108 [100, 118] | 108 [102, 114] | 114 [107, 120] | 117 [110, 123] |
| Transformer, seed 3 | 104 [96, 112] | 109 [103, 116] | 115 [108, 122] | 117 [111, 124] |

## test_c_double

500 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1221 [1166, 1279] | 612 [566, 663] | 1518 [1450, 1588] | 1468 [1394, 1545] | 35 |
| KF, high q | 382 [371, 393] | 344 [332, 355] | 426 [409, 442] | 373 [360, 387] | 35 |
| KF, best q | 402 [391, 412] | 394 [381, 407] | 413 [400, 426] | 397 [384, 410] | 34 |
| IMM, 2 CV modes (proposal) | 372 [361, 382] | 335 [323, 347] | 409 [394, 423] | 373 [360, 386] | 131 |
| IMM, CV + CT (7 modes) | 341 [331, 351] | 330 [317, 345] | 347 [335, 359] | 348 [335, 361] | 657 |
| Upper bound (known maneuvers) | 156 [149, 163] | 168 [157, 182] | 150 [142, 158] | 142 [133, 150] | 39 |
| GRU, seed 1 | 304 [294, 314] | 302 [289, 317] | 309 [298, 321] | 299 [287, 311] | 651 |
| GRU, seed 2 | 300 [291, 310] | 300 [287, 315] | 305 [294, 316] | 293 [282, 304] | 711 |
| GRU, seed 3 | 308 [298, 318] | 308 [293, 323] | 314 [301, 326] | 299 [288, 311] | 358 |
| Transformer, seed 1 | 308 [298, 318] | 303 [290, 317] | 314 [302, 326] | 305 [294, 318] | 604 |
| Transformer, seed 2 | 302 [293, 311] | 297 [284, 311] | 308 [297, 318] | 301 [289, 314] | 593 |
| Transformer, seed 3 | 306 [297, 315] | 298 [286, 311] | 312 [301, 323] | 310 [298, 322] | 604 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 304.0 [300.2, 307.8] | 303.2 [299.9, 307.6] | 309.4 [305.2, 313.6] | 296.9 [292.7, 299.3] |
| Transformer (3 seeds) | 3 | 305.1 [301.9, 307.7] | 299.4 [297.2, 303.2] | 311.3 [307.7, 314.0] | 305.3 [300.8, 309.7] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 1089.19 | 46.43 | 2351.14 | 939.74 |
| KF, high q | 12.14 | 8.53 | 17.50 | 10.09 |
| KF, best q | 9.44 | 8.78 | 10.42 | 9.10 |
| IMM, 2 CV modes (proposal) | 10.73 | 7.91 | 14.71 | 9.47 |
| IMM, CV + CT (7 modes) | 12.96 | 10.91 | 14.99 | 13.37 |
| Upper bound (known maneuvers) | 3.77 | 3.82 | 3.73 | 3.76 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | -33 [-37, -28] | -27 [-33, -21] | -33 [-39, -27] | -43 [-50, -35] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | -39 [-43, -35] | -33 [-39, -27] | -39 [-45, -33] | -47 [-55, -40] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | -35 [-39, -31] | -33 [-38, -27] | -35 [-41, -29] | -38 [-46, -31] |
| Transformer, seed 1 | GRU, seed 1 | +4 [-1, +8] (n.s.) | +1 [-5, +7] (n.s.) | +5 [-3, +11] (n.s.) | +7 [+1, +13] |
| Transformer, seed 2 | GRU, seed 2 | +2 [-2, +6] (n.s.) | -3 [-9, +3] (n.s.) | +2 [-2, +7] (n.s.) | +8 [+3, +14] |
| Transformer, seed 3 | GRU, seed 3 | -2 [-6, +1] (n.s.) | -10 [-15, -5] | -2 [-7, +3] (n.s.) | +10 [+5, +15] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -37 [-41, -32] | -28 [-34, -22] | -37 [-44, -31] | -49 [-57, -42] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -40 [-45, -36] | -30 [-36, -24] | -42 [-48, -35] | -55 [-63, -48] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -33 [-37, -28] | -23 [-29, -16] | -33 [-40, -26] | -49 [-56, -42] |
| Transformer, seed 1 | KF, best q | -94 [-100, -88] | -91 [-99, -81] | -99 [-107, -91] | -91 [-101, -82] |
| Transformer, seed 2 | KF, best q | -100 [-105, -94] | -97 [-105, -87] | -106 [-113, -98] | -96 [-105, -86] |
| Transformer, seed 3 | KF, best q | -96 [-102, -90] | -96 [-104, -87] | -101 [-109, -93] | -87 [-96, -79] |
| GRU, seed 1 | KF, best q | -98 [-104, -91] | -92 [-100, -83] | -104 [-112, -95] | -98 [-107, -89] |
| GRU, seed 2 | KF, best q | -101 [-107, -95] | -94 [-103, -85] | -108 [-116, -100] | -104 [-113, -95] |
| GRU, seed 3 | KF, best q | -94 [-100, -87] | -86 [-95, -77] | -100 [-108, -91] | -98 [-107, -89] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | better (-35.5 m, -10.4 %) | better (-30.9 m, -9.4 %) | better (-35.6 m, -10.3 %) | better (-42.8 m, -12.3 %) |
| Transformer vs GRU | 3 | indistinguishable (+1.1 m, +0.4 %) | indistinguishable (-3.8 m, -1.3 %) | indistinguishable (+1.9 m, +0.6 %) | worse (+8.4 m, +2.8 %) |
| GRU vs IMM (7 modes) | 3 | better (-36.6 m, -10.7 %) | better (-27.1 m, -8.2 %) | better (-37.4 m, -10.8 %) | better (-51.2 m, -14.7 %) |
| Transformer vs KF, best q | 3 | better (-96.5 m, -24.0 %) | better (-94.4 m, -24.0 %) | better (-102.0 m, -24.7 %) | better (-91.6 m, -23.1 %) |
| GRU vs KF, best q | 3 | better (-97.6 m, -24.3 %) | better (-90.6 m, -23.0 %) | better (-103.8 m, -25.1 %) | better (-99.9 m, -25.2 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | -333 | -97 | -420 | -420 |
| KF, high q | 8 | 22 | -5 | 9 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | 12 | 26 | 2 | 10 |
| IMM, CV + CT (7 modes) | 25 | 28 | 25 | 19 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | 40 | 41 | 39 | 38 |
| GRU, seed 2 | 41 | 42 | 41 | 41 |
| GRU, seed 3 | 38 | 38 | 38 | 38 |
| Transformer, seed 1 | 38 | 40 | 38 | 36 |
| Transformer, seed 2 | 41 | 43 | 40 | 38 |
| Transformer, seed 3 | 39 | 43 | 38 | 34 |
| GRU (3 seeds) | 40 | 40 | 39 | 39 |
| Transformer (3 seeds) | 39 | 42 | 39 | 36 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 7117 | 5748 | 5619 | 6776 |
| KF, low q | 1088 [993, 1182] | 1618 [1459, 1777] | 1709 [1564, 1844] | 1644 [1551, 1736] |
| KF, high q | 356 [336, 376] | 418 [393, 445] | 458 [423, 490] | 470 [441, 498] |
| KF, best q | 387 [367, 405] | 421 [398, 443] | 427 [400, 453] | 422 [400, 444] |
| IMM, 2 CV modes (proposal) | 360 [341, 378] | 409 [385, 432] | 430 [400, 459] | 437 [412, 462] |
| IMM, CV + CT (7 modes) | 339 [321, 358] | 361 [339, 381] | 363 [337, 389] | 328 [309, 349] |
| Upper bound (known maneuvers) | 150 [136, 164] | 163 [144, 183] | 144 [130, 158] | 145 [132, 158] |
| GRU, seed 1 | 304 [286, 324] | 309 [289, 331] | 326 [301, 351] | 301 [283, 321] |
| GRU, seed 2 | 297 [280, 315] | 306 [288, 325] | 320 [295, 345] | 300 [282, 319] |
| GRU, seed 3 | 310 [291, 331] | 310 [292, 328] | 328 [301, 356] | 307 [288, 328] |
| Transformer, seed 1 | 313 [294, 334] | 313 [295, 332] | 331 [304, 357] | 301 [281, 321] |
| Transformer, seed 2 | 304 [288, 321] | 307 [288, 327] | 321 [297, 343] | 301 [282, 320] |
| Transformer, seed 3 | 305 [288, 322] | 312 [296, 329] | 333 [308, 357] | 301 [285, 318] |

## test_d

500 tracks of 75 steps, T = 4 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1116 [1063, 1168] | 581 [526, 641] | 1372 [1310, 1434] | 1394 [1318, 1468] | 104 |
| KF, high q | 265 [256, 274] | 231 [222, 239] | 303 [289, 317] | 262 [251, 274] | 48 |
| KF, best q | 263 [255, 271] | 259 [249, 268] | 270 [261, 281] | 258 [248, 268] | 35 |
| IMM, 2 CV modes (proposal) | 239 [230, 247] | 179 [172, 186] | 285 [273, 298] | 256 [245, 268] | 141 |
| IMM, CV + CT (7 modes) | 190 [184, 197] | 163 [156, 170] | 203 [195, 211] | 215 [205, 224] | 693 |
| Upper bound (known maneuvers) | 112 [107, 116] | 120 [113, 126] | 103 [98, 109] | 109 [102, 116] | 40 |
| GRU, seed 1 | 887 [637, 1227] | 1126 [636, 1722] | 655 [610, 700] | 671 [627, 715] | 609 |
| GRU, seed 2 | 807 [635, 1050] | 975 [641, 1410] | 641 [595, 690] | 683 [632, 736] | 359 |
| GRU, seed 3 | 504 [447, 584] | 552 [441, 704] | 459 [433, 485] | 477 [449, 508] | 561 |
| Transformer, seed 1 | 355 [341, 369] | 343 [325, 361] | 359 [344, 375] | 369 [353, 386] | 598 |
| Transformer, seed 2 | 417 [391, 443] | 419 [381, 456] | 407 [383, 432] | 428 [400, 458] | 680 |
| Transformer, seed 3 | 411 [391, 430] | 409 [382, 436] | 404 [385, 424] | 422 [400, 445] | 984 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 732.8 [504.2, 887.0] | 884.2 [552.0, 1125.5] | 585.3 [458.9, 655.5] | 610.5 [477.2, 683.5] |
| Transformer (3 seeds) | 3 | 394.1 [354.8, 416.9] | 390.3 [343.0, 418.6] | 390.3 [359.4, 407.2] | 406.1 [368.5, 427.7] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 509.73 | 20.37 | 1155.49 | 437.98 |
| KF, high q | 3.87 | 2.27 | 6.50 | 2.88 |
| KF, best q | 2.71 | 2.36 | 3.32 | 2.45 |
| IMM, 2 CV modes (proposal) | 4.72 | 1.90 | 9.04 | 3.40 |
| IMM, CV + CT (7 modes) | 3.96 | 2.13 | 6.14 | 4.04 |
| Upper bound (known maneuvers) | 4.06 | 4.10 | 3.99 | 4.10 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | +165 [+153, +176] | +180 [+164, +196] | +156 [+144, +170] | +154 [+141, +167] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | +227 [+202, +251] | +255 [+219, +291] | +204 [+182, +227] | +213 [+186, +240] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | +220 [+202, +238] | +246 [+220, +272] | +201 [+184, +220] | +207 [+187, +228] |
| Transformer, seed 1 | GRU, seed 1 | -532 [-866, -290] | -783 [-1377, -301] | -296 [-332, -261] | -302 [-338, -266] |
| Transformer, seed 2 | GRU, seed 2 | -390 [-623, -229] | -556 [-992, -237] | -234 [-271, -201] | -256 [-297, -212] |
| Transformer, seed 3 | GRU, seed 3 | -94 [-170, -42] | -143 [-298, -32] | -55 [-71, -39] | -55 [-79, -32] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | +697 [+449, +1036] | +962 [+474, +1558] | +453 [+410, +495] | +456 [+414, +497] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | +617 [+446, +857] | +812 [+478, +1243] | +439 [+395, +486] | +469 [+419, +520] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | +314 [+258, +392] | +389 [+278, +541] | +256 [+233, +280] | +263 [+237, +290] |
| Transformer, seed 1 | KF, best q | +92 [+81, +103] | +84 [+70, +99] | +89 [+76, +101] | +110 [+98, +123] |
| Transformer, seed 2 | KF, best q | +154 [+130, +177] | +160 [+126, +194] | +137 [+115, +159] | +169 [+143, +197] |
| Transformer, seed 3 | KF, best q | +148 [+130, +166] | +150 [+125, +176] | +134 [+116, +151] | +163 [+143, +184] |
| GRU, seed 1 | KF, best q | +624 [+377, +962] | +867 [+382, +1462] | +385 [+343, +427] | +412 [+371, +453] |
| GRU, seed 2 | KF, best q | +544 [+374, +783] | +716 [+384, +1150] | +371 [+328, +417] | +425 [+376, +475] |
| GRU, seed 3 | KF, best q | +241 [+186, +319] | +293 [+185, +447] | +188 [+166, +211] | +219 [+195, +245] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | worse (+203.9 m, +107.2 %) | worse (+227.1 m, +139.2 %) | worse (+187.4 m, +92.3 %) | worse (+191.6 m, +89.3 %) |
| Transformer vs GRU | 3 | better (-338.7 m, -46.2 %) | better (-493.9 m, -55.9 %) | better (-195.0 m, -33.3 %) | better (-204.4 m, -33.5 %) |
| GRU vs IMM (7 modes) | 3 | worse (+542.5 m, +285.2 %) | worse (+721.0 m, +441.9 %) | worse (+382.3 m, +188.4 %) | worse (+396.0 m, +184.6 %) |
| Transformer vs KF, best q | 3 | worse (+131.3 m, +50.0 %) | worse (+131.5 m, +50.8 %) | worse (+119.9 m, +44.3 %) | worse (+147.6 m, +57.1 %) |
| GRU vs KF, best q | 3 | worse (+470.0 m, +178.9 %) | worse (+625.4 m, +241.7 %) | worse (+314.8 m, +116.4 %) | worse (+352.0 m, +136.2 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | -565 | -231 | -659 | -761 |
| KF, high q | -1 | 20 | -19 | -2 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | 16 | 58 | -9 | 1 |
| IMM, CV + CT (7 modes) | 48 | 69 | 40 | 29 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | -413 | -623 | -230 | -276 |
| GRU, seed 2 | -360 | -515 | -222 | -285 |
| GRU, seed 3 | -160 | -211 | -113 | -147 |
| Transformer, seed 1 | -61 | -61 | -53 | -74 |
| Transformer, seed 2 | -102 | -115 | -82 | -113 |
| Transformer, seed 3 | -98 | -108 | -80 | -110 |
| GRU (3 seeds) | -311 | -450 | -188 | -236 |
| Transformer (3 seeds) | -87 | -95 | -72 | -99 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 3068 | 3277 | 2776 | 2954 |
| KF, low q | 1058 [949, 1169] | 1391 [1262, 1517] | 1474 [1365, 1580] | 1531 [1428, 1629] |
| KF, high q | 249 [234, 264] | 288 [267, 307] | 313 [291, 338] | 355 [325, 385] |
| KF, best q | 256 [242, 271] | 272 [254, 289] | 267 [250, 285] | 286 [265, 306] |
| IMM, 2 CV modes (proposal) | 254 [236, 272] | 276 [257, 296] | 291 [271, 313] | 318 [293, 342] |
| IMM, CV + CT (7 modes) | 205 [190, 220] | 212 [198, 226] | 203 [189, 217] | 191 [179, 202] |
| Upper bound (known maneuvers) | 108 [97, 119] | 107 [98, 117] | 100 [90, 110] | 96 [85, 108] |
| GRU, seed 1 | 722 [642, 805] | 670 [596, 743] | 599 [540, 662] | 617 [535, 707] |
| GRU, seed 2 | 705 [622, 782] | 641 [570, 715] | 645 [546, 752] | 566 [505, 633] |
| GRU, seed 3 | 491 [447, 533] | 473 [433, 513] | 435 [387, 484] | 430 [394, 467] |
| Transformer, seed 1 | 384 [356, 412] | 369 [344, 395] | 334 [312, 356] | 345 [319, 372] |
| Transformer, seed 2 | 459 [407, 509] | 411 [375, 446] | 374 [337, 413] | 374 [339, 410] |
| Transformer, seed 3 | 445 [407, 485] | 417 [387, 447] | 382 [354, 411] | 364 [339, 391] |

## test_e

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, low q | 604 [602, 606] | 70 [68, 72] | 819 [815, 822] | 634 [631, 636] | 34 | 1305 [1299, 1312] | 62 | 46 [46, 48] |
| KF, high q | 130 [129, 131] | 122 [120, 124] | 154 [152, 157] | 116 [115, 118] | 34 | 175 [173, 187] | 46 | 2 [2, 2] |
| KF, best q | 137 [136, 138] | 139 [136, 141] | 144 [141, 146] | 130 [129, 132] | 34 | 155 [152, 165] | 52 | 2 [2, 2] |
| IMM, 2 CV modes (proposal) | 111 [109, 112] | 83 [81, 85] | 147 [145, 150] | 97 [96, 99] | 118 | 166 [163, 177] | 52 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 81 [79, 82] | 67 [64, 69] | 95 [93, 97] | 79 [77, 80] | 662 | 150 [143, 157] | 10 | 2 [2, 2] |
| Upper bound (known maneuvers) | 44 [42, 45] | 62 [59, 65] | 45 [43, 47] | 24 [23, 26] | 38 | 69 [66, 74] | -58 | 2 [2, 2] |
| GRU, seed 1 | 78 [77, 79] | 68 [65, 70] | 102 [100, 104] | 64 [63, 66] | 356 | 143 [135, 151] | 10 | 2 [2, 2] |
| GRU, seed 2 | 79 [77, 80] | 69 [67, 72] | 104 [102, 106] | 63 [62, 65] | 386 | 145 [138, 152] | 10 | 2 [2, 2] |
| GRU, seed 3 | 78 [77, 79] | 68 [66, 71] | 103 [100, 105] | 63 [62, 64] | 501 | 141 [133, 148] | 10 | 2 [2, 2] |
| Transformer, seed 1 | 81 [79, 82] | 71 [68, 75] | 104 [102, 106] | 68 [66, 69] | 673 | 141 [133, 148] | 10 | 2 [2, 2] |
| Transformer, seed 2 | 81 [80, 82] | 70 [67, 73] | 104 [102, 106] | 69 [67, 70] | 604 | 147 [139, 155] | 10 | 2 [2, 2] |
| Transformer, seed 3 | 82 [81, 83] | 72 [69, 75] | 104 [102, 106] | 70 [69, 72] | 748 | 135 [128, 143] | 10 | 2 [2, 2] |

Turn from 120 s to 180 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 207.8 m = 1.5 x 138.5 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 78.1 [77.8, 78.6] | 68.5 [67.8, 69.4] | 102.8 [102.1, 103.8] | 63.6 [63.0, 64.4] | 143.0 [140.5, 145.4] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 81.1 [80.7, 81.9] | 71.3 [70.0, 72.4] | 104.0 [103.8, 104.4] | 69.0 [67.9, 70.4] | 141.2 [135.4, 147.2] | 2 [2, 2] |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | +0 [-1, +1] (n.s.) | +5 [+3, +7] | +9 [+8, +10] | -11 [-12, -9] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | +0 [-0, +1] (n.s.) | +3 [+2, +5] | +10 [+8, +11] | -10 [-11, -9] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | +1 [+1, +2] | +6 [+4, +7] | +9 [+8, +10] | -8 [-9, -7] |
| Transformer, seed 1 | GRU, seed 1 | +3 [+2, +4] | +4 [+2, +6] | +2 [+1, +3] | +3 [+3, +4] |
| Transformer, seed 2 | GRU, seed 2 | +2 [+2, +3] | +1 [-1, +2] (n.s.) | +1 [-0, +1] (n.s.) | +5 [+4, +6] |
| Transformer, seed 3 | GRU, seed 3 | +4 [+3, +5] | +4 [+2, +5] | +1 [+1, +2] | +7 [+6, +9] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -3 [-3, -2] | +1 [+0, +2] | +7 [+6, +8] | -14 [-15, -13] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -2 [-3, -1] | +3 [+2, +4] | +9 [+8, +10] | -15 [-17, -14] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -3 [-3, -2] | +2 [+1, +3] | +8 [+7, +9] | -15 [-17, -14] |
| Transformer, seed 1 | KF, best q | -56 [-57, -54] | -67 [-70, -64] | -40 [-42, -38] | -62 [-64, -61] |
| Transformer, seed 2 | KF, best q | -56 [-57, -54] | -68 [-72, -65] | -39 [-41, -37] | -62 [-63, -60] |
| Transformer, seed 3 | KF, best q | -55 [-56, -53] | -66 [-69, -63] | -40 [-42, -38] | -60 [-62, -58] |
| GRU, seed 1 | KF, best q | -59 [-60, -58] | -71 [-73, -68] | -41 [-44, -39] | -66 [-67, -64] |
| GRU, seed 2 | KF, best q | -58 [-59, -57] | -69 [-72, -66] | -40 [-42, -38] | -67 [-69, -65] |
| GRU, seed 3 | KF, best q | -59 [-60, -58] | -70 [-73, -67] | -41 [-43, -39] | -67 [-69, -66] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | indistinguishable (+0.6 m, +0.8 %) | worse (+4.6 m, +6.9 %) | worse (+9.2 m, +9.7 %) | better (-9.6 m, -12.2 %) |
| Transformer vs GRU | 3 | worse (+3.1 m, +3.9 %) | indistinguishable (+2.8 m, +4.0 %) | indistinguishable (+1.2 m, +1.2 %) | worse (+5.4 m, +8.5 %) |
| GRU vs IMM (7 modes) | 3 | better (-2.4 m, -3.0 %) | worse (+1.9 m, +2.8 %) | worse (+8.0 m, +8.4 %) | better (-14.9 m, -19.0 %) |
| Transformer vs KF, best q | 3 | better (-55.4 m, -40.6 %) | better (-67.2 m, -48.5 %) | better (-39.5 m, -27.5 %) | better (-61.3 m, -47.0 %) |
| GRU vs KF, best q | 3 | better (-58.4 m, -42.8 %) | better (-70.0 m, -50.5 %) | better (-40.7 m, -28.4 %) | better (-66.6 m, -51.2 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|
| KF, low q | -504 | 89 | -682 | -476 |
| KF, high q | 7 | 22 | -11 | 13 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | 28 | 73 | -4 | 31 |
| IMM, CV + CT (7 modes) | 60 | 94 | 49 | 49 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | 63 | 92 | 42 | 62 |
| GRU, seed 2 | 63 | 90 | 40 | 63 |
| GRU, seed 3 | 63 | 91 | 41 | 64 |
| Transformer, seed 1 | 60 | 87 | 40 | 59 |
| Transformer, seed 2 | 60 | 89 | 40 | 58 |
| Transformer, seed 3 | 59 | 86 | 40 | 57 |
| GRU (3 seeds) | 63 | 91 | 41 | 63 |
| Transformer (3 seeds) | 60 | 88 | 40 | 58 |
