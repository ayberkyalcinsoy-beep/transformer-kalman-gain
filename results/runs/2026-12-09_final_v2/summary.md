# Run 2026-12-09_final_v2

- Config: Phase 5, main run: classical, learned (decision 19) and upper bound on Test-A to E of data v2
- Git commit: 211a7e021bfb0ffc3f2942da665f31456a15ba1f
- Created: 2026-12-09T05:19:52+00:00

## test_a

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1363 [1331, 1396] | 578 [559, 597] | 1719 [1675, 1762] | 1689 [1648, 1729] | 35 |
| KF, high q | 259 [255, 263] | 189 [188, 190] | 330 [324, 337] | 242 [239, 245] | 28 |
| KF, best q | 233 [232, 234] | 216 [215, 218] | 256 [254, 259] | 225 [223, 227] | 33 |
| IMM, 2 CV modes (proposal) | 231 [228, 234] | 155 [153, 156] | 298 [294, 302] | 228 [225, 230] | 189 |
| IMM, CV + CT (7 modes) | 181 [180, 183] | 142 [141, 144] | 207 [205, 209] | 199 [196, 201] | 574 |
| Upper bound (known maneuvers) | 93 [91, 94] | 97 [95, 99] | 89 [87, 91] | 91 [89, 93] | 33 |
| GRU, seed 1 | 166 [164, 167] | 129 [127, 130] | 192 [190, 193] | 180 [178, 182] | 340 |
| GRU, seed 2 | 165 [164, 167] | 128 [127, 130] | 191 [189, 193] | 181 [179, 183] | 330 |
| GRU, seed 3 | 165 [164, 167] | 128 [126, 130] | 191 [189, 193] | 181 [179, 183] | 346 |
| Transformer, seed 1 | 166 [165, 167] | 130 [128, 132] | 191 [189, 193] | 181 [179, 183] | 860 |
| Transformer, seed 2 | 166 [165, 167] | 130 [128, 132] | 191 [189, 193] | 181 [179, 183] | 847 |
| Transformer, seed 3 | 166 [165, 168] | 130 [129, 132] | 191 [189, 193] | 182 [180, 184] | 790 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 165.5 [165.4, 165.7] | 128.3 [128.1, 128.6] | 191.1 [190.8, 191.5] | 180.6 [180.2, 180.9] |
| Transformer (3 seeds) | 3 | 166.1 [166.0, 166.3] | 130.2 [129.9, 130.4] | 190.7 [190.6, 190.7] | 181.2 [180.7, 181.7] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 1079.25 | 55.38 | 2281.77 | 1059.07 |
| KF, high q | 6.26 | 2.12 | 12.65 | 3.92 |
| KF, best q | 2.92 | 2.16 | 4.18 | 2.39 |
| IMM, 2 CV modes (proposal) | 5.86 | 1.90 | 11.96 | 3.64 |
| IMM, CV + CT (7 modes) | 3.85 | 2.04 | 6.26 | 3.42 |
| Upper bound (known maneuvers) | 4.05 | 4.06 | 4.01 | 4.06 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | -15 [-16, -15] | -12 [-13, -11] | -17 [-18, -15] | -18 [-19, -17] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | -15 [-16, -14] | -13 [-14, -11] | -16 [-18, -15] | -17 [-19, -16] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | -15 [-16, -14] | -12 [-13, -11] | -16 [-18, -15] | -17 [-18, -16] |
| Transformer, seed 1 | GRU, seed 1 | +0 [-0, +1] (n.s.) | +2 [+1, +2] | -1 [-2, -0] | +1 [-0, +1] (n.s.) |
| Transformer, seed 2 | GRU, seed 2 | +1 [+0, +1] | +2 [+1, +2] | -0 [-1, +1] (n.s.) | +0 [-0, +1] (n.s.) |
| Transformer, seed 3 | GRU, seed 3 | +1 [+0, +1] | +2 [+2, +3] | -0 [-1, +0] (n.s.) | +1 [+0, +2] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -16 [-16, -15] | -14 [-15, -13] | -16 [-17, -15] | -19 [-20, -17] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -16 [-17, -15] | -14 [-15, -13] | -16 [-18, -15] | -18 [-19, -17] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -16 [-17, -15] | -14 [-16, -13] | -16 [-17, -15] | -18 [-19, -17] |
| Transformer, seed 1 | KF, best q | -67 [-69, -66] | -86 [-88, -84] | -66 [-68, -63] | -44 [-46, -42] |
| Transformer, seed 2 | KF, best q | -67 [-68, -66] | -86 [-88, -85] | -66 [-68, -63] | -44 [-45, -42] |
| Transformer, seed 3 | KF, best q | -67 [-68, -65] | -86 [-87, -84] | -66 [-68, -63] | -43 [-45, -41] |
| GRU, seed 1 | KF, best q | -67 [-69, -66] | -88 [-89, -86] | -65 [-67, -62] | -45 [-46, -43] |
| GRU, seed 2 | KF, best q | -68 [-69, -66] | -88 [-90, -86] | -66 [-68, -63] | -44 [-46, -42] |
| GRU, seed 3 | KF, best q | -68 [-69, -66] | -88 [-90, -87] | -65 [-68, -63] | -44 [-46, -42] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | better (-15.1 m, -8.4 %) | better (-12.3 m, -8.6 %) | better (-16.5 m, -7.9 %) | better (-17.5 m, -8.8 %) |
| Transformer vs GRU | 3 | indistinguishable (+0.6 m, +0.4 %) | worse (+1.9 m, +1.4 %) | indistinguishable (-0.4 m, -0.2 %) | indistinguishable (+0.6 m, +0.3 %) |
| GRU vs IMM (7 modes) | 3 | better (-15.7 m, -8.7 %) | better (-14.1 m, -9.9 %) | better (-16.0 m, -7.7 %) | better (-18.1 m, -9.1 %) |
| Transformer vs KF, best q | 3 | better (-67.0 m, -28.8 %) | better (-86.1 m, -39.8 %) | better (-65.7 m, -25.6 %) | better (-43.6 m, -19.4 %) |
| GRU vs KF, best q | 3 | better (-67.6 m, -29.0 %) | better (-87.9 m, -40.7 %) | better (-65.3 m, -25.5 %) | better (-44.2 m, -19.7 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | -805 | -303 | -873 | -1095 |
| KF, high q | -18 | 23 | -44 | -13 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | 1 | 52 | -25 | -2 |
| IMM, CV + CT (7 modes) | 37 | 62 | 29 | 20 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | 48 | 73 | 39 | 33 |
| GRU, seed 2 | 48 | 74 | 39 | 33 |
| GRU, seed 3 | 48 | 74 | 39 | 33 |
| Transformer, seed 1 | 48 | 72 | 39 | 33 |
| Transformer, seed 2 | 48 | 72 | 39 | 33 |
| Transformer, seed 3 | 48 | 72 | 39 | 32 |
| GRU (3 seeds) | 48 | 74 | 39 | 33 |
| Transformer (3 seeds) | 48 | 72 | 39 | 33 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 13459 | 11884 | 12015 | 11937 |
| KF, low q | 1345 [1279, 1410] | 1701 [1601, 1790] | 1901 [1819, 1979] | 1911 [1839, 1983] |
| KF, high q | 239 [234, 243] | 296 [288, 303] | 355 [345, 364] | 415 [402, 427] |
| KF, best q | 229 [226, 232] | 245 [241, 248] | 265 [261, 269] | 286 [280, 291] |
| IMM, 2 CV modes (proposal) | 236 [232, 240] | 276 [271, 281] | 316 [309, 322] | 357 [348, 365] |
| IMM, CV + CT (7 modes) | 198 [195, 201] | 203 [199, 206] | 219 [215, 222] | 209 [205, 213] |
| Upper bound (known maneuvers) | 93 [89, 97] | 91 [87, 95] | 88 [83, 92] | 82 [79, 86] |
| GRU, seed 1 | 184 [180, 188] | 190 [187, 194] | 196 [192, 199] | 197 [193, 201] |
| GRU, seed 2 | 185 [181, 188] | 189 [186, 193] | 195 [191, 199] | 195 [191, 199] |
| GRU, seed 3 | 185 [181, 188] | 189 [185, 192] | 195 [191, 199] | 196 [192, 200] |
| Transformer, seed 1 | 184 [181, 188] | 190 [186, 193] | 195 [191, 198] | 194 [190, 199] |
| Transformer, seed 2 | 185 [181, 188] | 189 [186, 193] | 195 [191, 198] | 195 [191, 199] |
| Transformer, seed 3 | 185 [181, 189] | 189 [185, 192] | 194 [191, 198] | 195 [191, 199] |

## test_b

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1550 [1516, 1582] | 813 [787, 839] | 1831 [1796, 1865] | 1998 [1952, 2042] | 31 |
| KF, high q | 377 [370, 384] | 188 [187, 189] | 531 [522, 539] | 347 [342, 352] | 40 |
| KF, best q | 276 [273, 279] | 215 [214, 217] | 345 [341, 349] | 253 [251, 256] | 28 |
| IMM, 2 CV modes (proposal) | 318 [312, 323] | 156 [155, 158] | 447 [441, 454] | 295 [291, 298] | 153 |
| IMM, CV + CT (7 modes) | 356 [347, 364] | 150 [148, 152] | 512 [499, 524] | 327 [321, 333] | 670 |
| Upper bound (known maneuvers) | 91 [89, 92] | 98 [96, 100] | 84 [82, 86] | 87 [85, 89] | 40 |
| GRU, seed 1 | 345 [332, 357] | 143 [141, 146] | 491 [473, 509] | 330 [319, 342] | 331 |
| GRU, seed 2 | 316 [306, 325] | 143 [140, 146] | 449 [434, 464] | 295 [287, 302] | 381 |
| GRU, seed 3 | 445 [416, 481] | 241 [159, 336] | 602 [576, 630] | 441 [414, 471] | 337 |
| Transformer, seed 1 | 267 [262, 272] | 146 [144, 149] | 370 [363, 376] | 248 [244, 251] | 788 |
| Transformer, seed 2 | 267 [261, 272] | 140 [138, 142] | 371 [364, 378] | 250 [246, 253] | 791 |
| Transformer, seed 3 | 264 [258, 269] | 146 [144, 149] | 364 [356, 371] | 247 [243, 250] | 717 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 368.7 [316.2, 444.7] | 176.0 [143.2, 241.5] | 514.4 [449.5, 602.4] | 355.5 [294.6, 441.5] |
| Transformer (3 seeds) | 3 | 265.9 [263.9, 267.0] | 144.2 [140.3, 146.1] | 368.0 [363.6, 371.0] | 247.9 [246.6, 249.6] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 2117.85 | 109.21 | 4476.40 | 2107.84 |
| KF, high q | 19.15 | 2.10 | 45.64 | 9.61 |
| KF, best q | 5.50 | 2.14 | 10.96 | 3.27 |
| IMM, 2 CV modes (proposal) | 13.64 | 1.90 | 32.31 | 6.44 |
| IMM, CV + CT (7 modes) | 29.53 | 2.11 | 71.35 | 15.31 |
| Upper bound (known maneuvers) | 4.08 | 4.04 | 4.12 | 4.08 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | -89 [-93, -84] | -4 [-6, -2] | -142 [-149, -134] | -80 [-84, -75] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | -89 [-93, -84] | -10 [-12, -8] | -141 [-147, -134] | -77 [-82, -73] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | -92 [-96, -87] | -4 [-6, -2] | -148 [-155, -141] | -80 [-85, -76] |
| Transformer, seed 1 | GRU, seed 1 | -78 [-87, -70] | +3 [+1, +5] | -122 [-134, -108] | -83 [-93, -73] |
| Transformer, seed 2 | GRU, seed 2 | -49 [-55, -44] | -3 [-5, -1] | -79 [-88, -69] | -45 [-52, -39] |
| Transformer, seed 3 | GRU, seed 3 | -181 [-215, -154] | -95 [-190, -13] | -239 [-262, -217] | -195 [-224, -168] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -11 [-17, -4] | -7 [-9, -5] | -20 [-30, -10] | +3 [-7, +14] (n.s.) |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -40 [-44, -35] | -7 [-9, -5] | -62 [-70, -54] | -32 [-38, -26] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | +89 [+63, +122] | +91 [+9, +185] | +91 [+71, +112] | +114 [+88, +144] |
| Transformer, seed 1 | KF, best q | -9 [-13, -5] | -69 [-72, -67] | +24 [+19, +30] | -6 [-9, -3] |
| Transformer, seed 2 | KF, best q | -9 [-13, -5] | -75 [-77, -73] | +26 [+19, +32] | -4 [-7, -1] |
| Transformer, seed 3 | KF, best q | -12 [-16, -8] | -69 [-72, -67] | +18 [+12, +25] | -7 [-10, -4] |
| GRU, seed 1 | KF, best q | +69 [+58, +80] | -72 [-74, -70] | +146 [+129, +163] | +77 [+65, +88] |
| GRU, seed 2 | KF, best q | +40 [+32, +48] | -72 [-75, -69] | +104 [+90, +117] | +41 [+34, +49] |
| GRU, seed 3 | KF, best q | +169 [+140, +204] | +26 [-57, +121] (n.s.) | +257 [+232, +282] | +188 [+160, +218] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | better (-89.9 m, -25.3 %) | better (-6.1 m, -4.1 %) | better (-143.6 m, -28.1 %) | better (-79.2 m, -24.2 %) |
| Transformer vs GRU | 3 | better (-102.8 m, -27.9 %) | indistinguishable (-31.8 m, -18.1 %) | better (-146.3 m, -28.4 %) | better (-107.6 m, -30.3 %) |
| GRU vs IMM (7 modes) | 3 | indistinguishable (+12.9 m, +3.6 %) | indistinguishable (+25.7 m, +17.1 %) | indistinguishable (+2.8 m, +0.5 %) | indistinguishable (+28.4 m, +8.7 %) |
| Transformer vs KF, best q | 3 | better (-10.1 m, -3.6 %) | better (-71.1 m, -33.0 %) | worse (+22.8 m, +6.6 %) | better (-5.6 m, -2.2 %) |
| GRU vs KF, best q | 3 | worse (+92.7 m, +33.6 %) | indistinguishable (-39.3 m, -18.2 %) | worse (+169.1 m, +49.0 %) | worse (+102.0 m, +40.2 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | -687 | -510 | -568 | -1050 |
| KF, high q | -55 | 23 | -71 | -56 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | -23 | 50 | -39 | -25 |
| IMM, CV + CT (7 modes) | -43 | 55 | -64 | -44 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | -37 | 61 | -56 | -46 |
| GRU, seed 2 | -22 | 61 | -40 | -25 |
| GRU, seed 3 | -91 | -22 | -98 | -113 |
| Transformer, seed 1 | 5 | 59 | -9 | 4 |
| Transformer, seed 2 | 5 | 64 | -10 | 2 |
| Transformer, seed 3 | 7 | 59 | -7 | 4 |
| GRU (3 seeds) | -50 | 33 | -65 | -61 |
| Transformer (3 seeds) | 5 | 61 | -9 | 3 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 5-6 | 6-7 | 7-8 |
|---|---|---|---|
| steps | 18762 | 16064 | 14210 |
| KF, low q | 1960 [1905, 2011] | 1841 [1792, 1888] | 1633 [1585, 1678] |
| KF, high q | 508 [496, 520] | 544 [530, 557] | 545 [530, 558] |
| KF, best q | 330 [325, 336] | 352 [345, 359] | 356 [349, 363] |
| IMM, 2 CV modes (proposal) | 426 [418, 435] | 459 [449, 468] | 462 [451, 472] |
| IMM, CV + CT (7 modes) | 354 [343, 364] | 519 [502, 534] | 658 [639, 677] |
| Upper bound (known maneuvers) | 85 [82, 89] | 85 [82, 88] | 80 [76, 83] |
| GRU, seed 1 | 282 [272, 291] | 457 [442, 472] | 701 [672, 730] |
| GRU, seed 2 | 266 [259, 272] | 424 [411, 437] | 633 [609, 655] |
| GRU, seed 3 | 322 [307, 339] | 576 [547, 602] | 861 [810, 911] |
| Transformer, seed 1 | 259 [255, 264] | 376 [368, 383] | 472 [464, 480] |
| Transformer, seed 2 | 259 [254, 264] | 370 [363, 377] | 481 [471, 490] |
| Transformer, seed 3 | 252 [247, 256] | 362 [354, 370] | 474 [463, 483] |

## test_c_sigma125

500 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1364 [1309, 1416] | 580 [551, 608] | 1742 [1675, 1809] | 1671 [1612, 1730] | 31 |
| KF, high q | 204 [196, 212] | 94 [93, 95] | 297 [286, 308] | 178 [174, 183] | 27 |
| KF, best q | 141 [138, 143] | 107 [107, 108] | 180 [175, 185] | 126 [125, 128] | 31 |
| IMM, 2 CV modes (proposal) | 178 [173, 183] | 72 [71, 73] | 260 [253, 267] | 161 [158, 163] | 141 |
| IMM, CV + CT (7 modes) | 113 [111, 114] | 69 [68, 70] | 142 [140, 145] | 125 [122, 127] | 703 |
| Upper bound (known maneuvers) | 46 [46, 47] | 48 [47, 49] | 45 [43, 46] | 46 [45, 48] | 40 |
| GRU, seed 1 | 103 [102, 105] | 65 [62, 68] | 132 [130, 133] | 112 [110, 114] | 344 |
| GRU, seed 2 | 102 [101, 104] | 63 [61, 64] | 130 [128, 132] | 112 [110, 114] | 283 |
| GRU, seed 3 | 103 [101, 104] | 63 [61, 65] | 131 [129, 133] | 113 [111, 115] | 329 |
| Transformer, seed 1 | 104 [103, 106] | 66 [64, 68] | 131 [129, 133] | 113 [111, 115] | 758 |
| Transformer, seed 2 | 104 [102, 105] | 66 [64, 67] | 131 [129, 133] | 112 [110, 115] | 723 |
| Transformer, seed 3 | 103 [102, 104] | 65 [64, 67] | 130 [128, 132] | 113 [111, 115] | 797 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 103.0 [102.5, 103.5] | 63.5 [62.9, 64.6] | 130.8 [130.0, 131.6] | 112.2 [111.8, 112.6] |
| Transformer (3 seeds) | 3 | 103.6 [103.0, 104.1] | 65.6 [65.3, 65.9] | 130.6 [129.7, 131.4] | 112.8 [112.5, 113.3] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 1089.21 | 55.68 | 2375.03 | 1035.10 |
| KF, high q | 4.80 | 0.52 | 11.74 | 2.31 |
| KF, best q | 1.34 | 0.53 | 2.69 | 0.79 |
| IMM, 2 CV modes (proposal) | 4.75 | 0.48 | 11.73 | 2.18 |
| IMM, CV + CT (7 modes) | 2.21 | 0.58 | 4.43 | 1.85 |
| Upper bound (known maneuvers) | 4.14 | 4.09 | 4.18 | 4.17 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | -9 [-10, -8] | -3 [-4, -2] | -11 [-13, -9] | -11 [-13, -10] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | -9 [-10, -8] | -3 [-5, -2] | -12 [-14, -10] | -12 [-13, -11] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | -10 [-11, -9] | -4 [-5, -2] | -13 [-15, -11] | -12 [-13, -11] |
| Transformer, seed 1 | GRU, seed 1 | +1 [-0, +2] (n.s.) | +1 [-2, +4] (n.s.) | -0 [-1, +1] (n.s.) | +2 [+0, +3] |
| Transformer, seed 2 | GRU, seed 2 | +1 [+1, +2] | +3 [+2, +4] | +1 [+0, +2] | +0 [-1, +1] (n.s.) |
| Transformer, seed 3 | GRU, seed 3 | +0 [-1, +1] (n.s.) | +2 [+1, +3] | -1 [-2, -0] | -0 [-1, +1] (n.s.) |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -9 [-10, -8] | -4 [-7, -1] | -11 [-13, -9] | -13 [-14, -11] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -10 [-11, -9] | -6 [-7, -5] | -12 [-14, -11] | -12 [-13, -11] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -10 [-11, -9] | -6 [-7, -4] | -12 [-14, -10] | -12 [-13, -11] |
| Transformer, seed 1 | KF, best q | -36 [-39, -34] | -42 [-43, -40] | -49 [-54, -44] | -13 [-15, -11] |
| Transformer, seed 2 | KF, best q | -37 [-40, -35] | -42 [-43, -40] | -49 [-54, -44] | -14 [-16, -12] |
| Transformer, seed 3 | KF, best q | -38 [-40, -35] | -42 [-44, -40] | -50 [-55, -45] | -14 [-16, -12] |
| GRU, seed 1 | KF, best q | -37 [-40, -35] | -43 [-45, -40] | -48 [-53, -44] | -15 [-17, -12] |
| GRU, seed 2 | KF, best q | -38 [-41, -36] | -45 [-46, -43] | -50 [-55, -45] | -14 [-16, -12] |
| GRU, seed 3 | KF, best q | -38 [-40, -35] | -44 [-46, -43] | -49 [-54, -44] | -14 [-16, -12] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | better (-9.1 m, -8.1 %) | better (-3.3 m, -4.8 %) | better (-11.8 m, -8.3 %) | better (-11.7 m, -9.4 %) |
| Transformer vs GRU | 3 | indistinguishable (+0.6 m, +0.6 %) | indistinguishable (+2.1 m, +3.3 %) | indistinguishable (-0.2 m, -0.1 %) | indistinguishable (+0.6 m, +0.5 %) |
| GRU vs IMM (7 modes) | 3 | better (-9.7 m, -8.6 %) | better (-5.4 m, -7.9 %) | better (-11.6 m, -8.1 %) | better (-12.3 m, -9.9 %) |
| Transformer vs KF, best q | 3 | better (-37.0 m, -26.3 %) | better (-41.9 m, -39.0 %) | better (-49.4 m, -27.4 %) | better (-13.6 m, -10.8 %) |
| GRU vs KF, best q | 3 | better (-37.6 m, -26.8 %) | better (-44.0 m, -40.9 %) | better (-49.2 m, -27.3 %) | better (-14.2 m, -11.2 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | -1299 | -792 | -1156 | -1927 |
| KF, high q | -67 | 23 | -86 | -65 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | -39 | 59 | -59 | -43 |
| IMM, CV + CT (7 modes) | 30 | 65 | 28 | 2 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | 39 | 72 | 36 | 18 |
| GRU, seed 2 | 41 | 75 | 37 | 18 |
| GRU, seed 3 | 40 | 75 | 36 | 17 |
| Transformer, seed 1 | 39 | 70 | 36 | 16 |
| Transformer, seed 2 | 39 | 70 | 36 | 17 |
| Transformer, seed 3 | 40 | 71 | 37 | 17 |
| GRU (3 seeds) | 40 | 74 | 36 | 18 |
| Transformer (3 seeds) | 39 | 70 | 37 | 17 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 6159 | 6156 | 5512 | 6159 |
| KF, low q | 1229 [1132, 1329] | 1736 [1614, 1849] | 1985 [1867, 2095] | 1941 [1828, 2049] |
| KF, high q | 170 [163, 177] | 248 [237, 258] | 327 [313, 341] | 395 [376, 415] |
| KF, best q | 130 [127, 133] | 157 [153, 162] | 193 [186, 199] | 226 [217, 235] |
| IMM, 2 CV modes (proposal) | 178 [173, 182] | 227 [220, 233] | 281 [271, 290] | 331 [319, 344] |
| IMM, CV + CT (7 modes) | 132 [128, 135] | 135 [132, 139] | 148 [145, 152] | 153 [148, 159] |
| Upper bound (known maneuvers) | 45 [42, 48] | 45 [42, 48] | 46 [42, 49] | 44 [41, 47] |
| GRU, seed 1 | 122 [118, 125] | 127 [124, 131] | 135 [131, 139] | 143 [138, 147] |
| GRU, seed 2 | 121 [117, 124] | 125 [121, 128] | 132 [128, 137] | 141 [137, 146] |
| GRU, seed 3 | 122 [119, 126] | 125 [121, 128] | 134 [130, 138] | 142 [138, 147] |
| Transformer, seed 1 | 124 [121, 128] | 127 [123, 130] | 135 [131, 139] | 139 [134, 144] |
| Transformer, seed 2 | 124 [120, 127] | 126 [122, 130] | 133 [129, 138] | 140 [135, 145] |
| Transformer, seed 3 | 122 [119, 126] | 126 [122, 129] | 133 [129, 137] | 138 [133, 143] |

## test_c_sigma500

500 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1387 [1338, 1438] | 613 [587, 640] | 1734 [1668, 1798] | 1706 [1651, 1763] | 33 |
| KF, high q | 418 [414, 423] | 375 [372, 379] | 466 [458, 474] | 411 [406, 416] | 32 |
| KF, best q | 441 [438, 444] | 431 [427, 434] | 452 [447, 456] | 441 [436, 446] | 48 |
| IMM, 2 CV modes (proposal) | 408 [404, 412] | 367 [363, 372] | 447 [441, 453] | 412 [407, 417] | 144 |
| IMM, CV + CT (7 modes) | 402 [398, 405] | 387 [382, 392] | 409 [403, 413] | 416 [411, 421] | 659 |
| Upper bound (known maneuvers) | 179 [176, 182] | 186 [180, 192] | 175 [170, 180] | 172 [166, 177] | 32 |
| GRU, seed 1 | 351 [348, 354] | 339 [334, 344] | 360 [355, 366] | 357 [352, 363] | 331 |
| GRU, seed 2 | 352 [348, 355] | 339 [334, 344] | 361 [356, 366] | 359 [353, 364] | 345 |
| GRU, seed 3 | 349 [346, 353] | 334 [330, 339] | 360 [354, 365] | 358 [352, 363] | 352 |
| Transformer, seed 1 | 353 [350, 356] | 340 [335, 345] | 362 [356, 367] | 362 [356, 367] | 782 |
| Transformer, seed 2 | 350 [347, 353] | 334 [330, 339] | 361 [356, 366] | 359 [354, 365] | 787 |
| Transformer, seed 3 | 350 [347, 353] | 334 [329, 339] | 360 [355, 365] | 360 [354, 365] | 763 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 350.7 [349.3, 351.5] | 337.3 [334.5, 338.7] | 360.3 [359.8, 360.9] | 358.0 [357.5, 358.7] |
| Transformer (3 seeds) | 3 | 351.0 [349.8, 353.0] | 335.9 [333.7, 339.8] | 361.1 [360.4, 361.6] | 360.3 [359.3, 361.6] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 1118.63 | 62.50 | 2324.84 | 1077.10 |
| KF, high q | 12.79 | 8.35 | 19.29 | 10.43 |
| KF, best q | 9.40 | 8.55 | 10.60 | 9.02 |
| IMM, 2 CV modes (proposal) | 11.22 | 7.82 | 16.02 | 9.70 |
| IMM, CV + CT (7 modes) | 11.88 | 10.25 | 13.67 | 11.91 |
| Upper bound (known maneuvers) | 3.79 | 3.85 | 3.74 | 3.75 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | -49 [-51, -47] | -47 [-50, -44] | -47 [-50, -44] | -55 [-58, -51] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | -52 [-54, -50] | -53 [-56, -49] | -47 [-50, -44] | -57 [-60, -54] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | -52 [-54, -50] | -53 [-56, -50] | -48 [-51, -45] | -56 [-60, -53] |
| Transformer, seed 1 | GRU, seed 1 | +2 [+1, +3] | +1 [-1, +3] (n.s.) | +1 [-1, +3] (n.s.) | +4 [+2, +6] |
| Transformer, seed 2 | GRU, seed 2 | -1 [-3, +0] (n.s.) | -4 [-7, -2] | +0 [-2, +2] (n.s.) | +1 [-2, +3] (n.s.) |
| Transformer, seed 3 | GRU, seed 3 | +0 [-1, +2] (n.s.) | -1 [-3, +1] (n.s.) | +1 [-1, +3] (n.s.) | +2 [-0, +4] (n.s.) |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -51 [-53, -49] | -48 [-51, -45] | -48 [-51, -45] | -59 [-62, -55] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -50 [-52, -48] | -48 [-51, -45] | -48 [-51, -45] | -57 [-61, -54] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -52 [-54, -50] | -52 [-56, -49] | -49 [-52, -46] | -58 [-62, -55] |
| Transformer, seed 1 | KF, best q | -88 [-90, -86] | -91 [-94, -88] | -90 [-94, -87] | -80 [-84, -76] |
| Transformer, seed 2 | KF, best q | -91 [-93, -89] | -97 [-100, -93] | -91 [-94, -87] | -82 [-86, -78] |
| Transformer, seed 3 | KF, best q | -91 [-93, -89] | -97 [-100, -94] | -92 [-95, -88] | -81 [-85, -78] |
| GRU, seed 1 | KF, best q | -90 [-92, -88] | -92 [-96, -88] | -92 [-95, -88] | -84 [-88, -80] |
| GRU, seed 2 | KF, best q | -89 [-92, -87] | -92 [-96, -89] | -91 [-95, -88] | -82 [-86, -79] |
| GRU, seed 3 | KF, best q | -92 [-94, -90] | -96 [-100, -93] | -92 [-96, -89] | -83 [-87, -79] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | better (-50.8 m, -12.7 %) | better (-50.9 m, -13.2 %) | better (-47.5 m, -11.6 %) | better (-56.0 m, -13.4 %) |
| Transformer vs GRU | 3 | indistinguishable (+0.3 m, +0.1 %) | indistinguishable (-1.3 m, -0.4 %) | indistinguishable (+0.7 m, +0.2 %) | indistinguishable (+2.3 m, +0.6 %) |
| GRU vs IMM (7 modes) | 3 | better (-51.1 m, -12.7 %) | better (-49.6 m, -12.8 %) | better (-48.2 m, -11.8 %) | better (-58.2 m, -14.0 %) |
| Transformer vs KF, best q | 3 | better (-90.0 m, -20.4 %) | better (-94.9 m, -22.0 %) | better (-90.9 m, -20.1 %) | better (-81.0 m, -18.4 %) |
| GRU vs KF, best q | 3 | better (-90.3 m, -20.5 %) | better (-93.5 m, -21.7 %) | better (-91.6 m, -20.3 %) | better (-83.2 m, -18.9 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | -361 | -74 | -464 | -469 |
| KF, high q | 9 | 23 | -5 | 11 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | 13 | 26 | 2 | 11 |
| IMM, CV + CT (7 modes) | 15 | 18 | 16 | 9 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | 34 | 38 | 33 | 31 |
| GRU, seed 2 | 34 | 38 | 33 | 31 |
| GRU, seed 3 | 35 | 39 | 33 | 31 |
| Transformer, seed 1 | 34 | 37 | 33 | 30 |
| Transformer, seed 2 | 35 | 39 | 33 | 30 |
| Transformer, seed 3 | 35 | 40 | 33 | 30 |
| GRU (3 seeds) | 34 | 38 | 33 | 31 |
| Transformer (3 seeds) | 34 | 39 | 33 | 30 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 7117 | 5748 | 5619 | 6776 |
| KF, low q | 1286 [1213, 1359] | 1779 [1639, 1908] | 1911 [1783, 2039] | 1937 [1836, 2034] |
| KF, high q | 397 [390, 405] | 441 [428, 455] | 480 [466, 495] | 535 [520, 550] |
| KF, best q | 436 [429, 443] | 446 [436, 457] | 454 [446, 462] | 472 [463, 480] |
| IMM, 2 CV modes (proposal) | 403 [396, 411] | 432 [421, 445] | 455 [444, 466] | 493 [482, 504] |
| IMM, CV + CT (7 modes) | 409 [400, 417] | 416 [404, 428] | 410 [402, 419] | 401 [392, 409] |
| Upper bound (known maneuvers) | 175 [166, 185] | 187 [174, 201] | 171 [159, 182] | 170 [160, 180] |
| GRU, seed 1 | 358 [349, 366] | 364 [351, 378] | 359 [348, 368] | 362 [352, 371] |
| GRU, seed 2 | 356 [348, 364] | 368 [355, 382] | 361 [351, 370] | 360 [350, 369] |
| GRU, seed 3 | 353 [345, 362] | 365 [352, 379] | 361 [350, 371] | 361 [351, 369] |
| Transformer, seed 1 | 357 [349, 365] | 367 [355, 381] | 362 [352, 371] | 361 [352, 370] |
| Transformer, seed 2 | 359 [350, 367] | 367 [354, 380] | 360 [350, 370] | 360 [351, 368] |
| Transformer, seed 3 | 355 [348, 363] | 365 [352, 378] | 360 [350, 369] | 363 [353, 372] |

## test_d

500 tracks of 75 steps, T = 4 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1280 [1235, 1328] | 557 [530, 583] | 1622 [1566, 1681] | 1601 [1544, 1655] | 37 |
| KF, high q | 287 [283, 290] | 248 [245, 250] | 332 [326, 340] | 278 [274, 283] | 24 |
| KF, best q | 284 [282, 286] | 276 [273, 279] | 296 [293, 300] | 281 [277, 284] | 27 |
| IMM, 2 CV modes (proposal) | 261 [257, 264] | 195 [191, 198] | 317 [312, 322] | 273 [269, 277] | 131 |
| IMM, CV + CT (7 modes) | 225 [222, 227] | 186 [183, 190] | 251 [247, 254] | 246 [242, 249] | 611 |
| Upper bound (known maneuvers) | 127 [125, 129] | 130 [127, 134] | 123 [119, 127] | 127 [123, 131] | 42 |
| GRU, seed 1 | 6030840305994244754968477171712 [1073147258840713892200448, 10445716057427923857657974226944] | 9295360902935356379288930615296 [1633491234797717347631104, 16301378204675997421422203895808] | 252493887666423989272576 [1691706110788001595392, 442243757337753289752576] | 155937577717153707837095936 [9569003579016631812096, 272313649262688533701722112] | 341 |
| GRU, seed 2 | 5746006 [647, 9952374] | 4970558 [619, 8681747] | 7273691 [635, 12799801] | 4317895 [648, 7570394] | 328 |
| GRU, seed 3 | 72012703723 [11797087, 119015530415] | 57520973274 [7729105, 100607056161] | 104853771953 [119295, 184436498670] | 378619194 [258620, 659653309] | 371 |
| Transformer, seed 1 | 291 [287, 294] | 272 [268, 276] | 308 [302, 314] | 296 [291, 302] | 764 |
| Transformer, seed 2 | 284 [281, 288] | 263 [259, 267] | 303 [297, 308] | 292 [287, 297] | 798 |
| Transformer, seed 3 | 301 [296, 306] | 280 [274, 285] | 320 [312, 327] | 310 [303, 316] | 726 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 2010280101998081678814484627456.0 [5746005.8, 6030840305994244754968477171712.0] | 3098453634311785647412961345536.0 [4970557.5, 9295360902935356379288930615296.0] | 84164629222176287883264.0 [7273690.8, 252493887666423989272576.0] | 51979192572384566415720448.0 [4317895.3, 155937577717153707837095936.0] |
| Transformer (3 seeds) | 3 | 291.9 [284.2, 301.1] | 271.6 [263.3, 279.7] | 310.2 [302.6, 319.8] | 299.5 [292.3, 309.6] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 525.80 | 27.81 | 1140.29 | 515.67 |
| KF, high q | 4.11 | 2.21 | 7.16 | 3.03 |
| KF, best q | 2.63 | 2.29 | 3.21 | 2.40 |
| IMM, 2 CV modes (proposal) | 4.77 | 1.91 | 9.19 | 3.43 |
| IMM, CV + CT (7 modes) | 3.59 | 2.07 | 5.58 | 3.38 |
| Upper bound (known maneuvers) | 4.00 | 4.03 | 3.94 | 4.03 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | +66 [+63, +69] | +85 [+82, +89] | +57 [+52, +63] | +51 [+46, +55] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | +60 [+57, +62] | +77 [+74, +80] | +52 [+47, +57] | +47 [+42, +51] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | +77 [+72, +81] | +93 [+89, +98] | +69 [+63, +75] | +64 [+58, +69] |
| Transformer, seed 1 | GRU, seed 1 | -6030840305994244754968477171712 [-10445716057427923857657974226944, -1073147258840713892200448] | -9295360902935356379288930615296 [-16301378204675997421422203895808, -1633491234797717347631104] | -252493887666423989272576 [-442243757337753289752576, -1691706110788001595392] | -155937577717153707837095936 [-272313649262688533701722112, -9569003579016631812096] |
| Transformer, seed 2 | GRU, seed 2 | -5745722 [-9952092, -364] | -4970294 [-8681482, -356] | -7273388 [-12799502, -333] | -4317603 [-7570099, -357] |
| Transformer, seed 3 | GRU, seed 3 | -72012703422 [-119015530111, -11796786] | -57520972994 [-100607055884, -7728821] | -104853771633 [-184436498351, -118973] | -378618884 [-659653002, -258317] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | +6030840305994244754968477171712 [+1073147258840713892200448, +10445716057427923857657974226944] | +9295360902935356379288930615296 [+1633491234797717347631104, +16301378204675997421422203895808] | +252493887666423989272576 [+1691706110788001595392, +442243757337753289752576] | +155937577717153707837095936 [+9569003579016631812096, +272313649262688533701722112] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | +5745781 [+422, +9952151] | +4970371 [+432, +8681559] | +7273440 [+385, +12799550] | +4317650 [+402, +7570148] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | +72012703499 [+11796865, +119015530189] | +57520973088 [+7728918, +100607055975] | +104853771703 [+119042, +184436498418] | +378618948 [+258375, +659653063] |
| Transformer, seed 1 | KF, best q | +6 [+3, +9] | -4 [-8, -1] | +12 [+8, +16] | +16 [+11, +20] |
| Transformer, seed 2 | KF, best q | -0 [-3, +2] (n.s.) | -13 [-16, -10] | +6 [+2, +10] | +11 [+7, +15] |
| Transformer, seed 3 | KF, best q | +17 [+13, +21] | +4 [-1, +8] (n.s.) | +24 [+18, +29] | +29 [+23, +34] |
| GRU, seed 1 | KF, best q | +6030840305994244754968477171712 [+1073147258840713892200448, +10445716057427923857657974226944] | +9295360902935356379288930615296 [+1633491234797717347631104, +16301378204675997421422203895808] | +252493887666423989272576 [+1691706110788001595392, +442243757337753289752576] | +155937577717153707837095936 [+9569003579016631812096, +272313649262688533701722112] |
| GRU, seed 2 | KF, best q | +5745722 [+363, +9952091] | +4970281 [+343, +8681469] | +7273395 [+339, +12799508] | +4317615 [+368, +7570112] |
| GRU, seed 3 | KF, best q | +72012703439 [+11796804, +119015530129] | +57520972998 [+7728828, +100607055885] | +104853771657 [+118996, +184436498373] | +378618913 [+258341, +659653027] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | worse (+67.4 m, +30.0 %) | worse (+85.3 m, +45.8 %) | worse (+59.5 m, +23.7 %) | worse (+53.7 m, +21.8 %) |
| Transformer vs GRU | 3 | better (-2010280101998081678814484627456.0 m, -100.0 %) | better (-3098453634311785647412961345536.0 m, -100.0 %) | better (-84164629222176287883264.0 m, -100.0 %) | better (-51979192572384566415720448.0 m, -100.0 %) |
| GRU vs IMM (7 modes) | 3 | worse (+2010280101998081678814484627456.0 m, +895113440951832414635511775232.0 %) | worse (+3098453634311785647412961345536.0 m, +1663029683701023877627367129088.0 %) | worse (+84164629222176287883264.0 m, +33571646355627711660032.0 %) | worse (+51979192572384566415720448.0 m, +21146258415320499102941184.0 %) |
| Transformer vs KF, best q | 3 | indistinguishable (+7.7 m, +2.7 %) | indistinguishable (-4.5 m, -1.6 %) | worse (+14.0 m, +4.7 %) | worse (+18.6 m, +6.6 %) |
| GRU vs KF, best q | 3 | worse (+2010280101998081678814484627456.0 m, +707169859669762239174195281920.0 %) | worse (+3098453634311785647412961345536.0 m, +1122143100573787473430242656256.0 %) | worse (+84164629222176287883264.0 m, +28419474443300637769728.0 %) | worse (+51979192572384566415720448.0 m, +18509540005919901381296128.0 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | -633 | -193 | -766 | -858 |
| KF, high q | -1 | 19 | -21 | 2 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | 15 | 56 | -12 | 5 |
| IMM, CV + CT (7 modes) | 38 | 62 | 26 | 23 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | -3836191271038144527431867826176 | -6378837481414474591363127050240 | -145820649286979997925376 | -101295270736729627609268224 |
| GRU, seed 2 | -3654828 | -3410800 | -4200542 | -2804673 |
| GRU, seed 3 | -45806967242 | -39473124536 | -60555307713 | -245946525 |
| Transformer, seed 1 | -4 | 3 | -7 | -10 |
| Transformer, seed 2 | 0 | 9 | -4 | -7 |
| Transformer, seed 3 | -11 | -2 | -14 | -19 |
| GRU (3 seeds) | -1278730423679381602968948178944 | -2126279160471491718104360157184 | -48606883095680196280320 | -33765090245576536809799680 |
| Transformer (3 seeds) | -5 | 3 | -8 | -12 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 3068 | 3277 | 2776 | 2954 |
| KF, low q | 1209 [1133, 1286] | 1620 [1507, 1720] | 1793 [1683, 1896] | 1817 [1708, 1922] |
| KF, high q | 274 [268, 281] | 315 [305, 324] | 355 [342, 366] | 381 [367, 395] |
| KF, best q | 282 [276, 287] | 297 [290, 303] | 300 [293, 307] | 306 [298, 314] |
| IMM, 2 CV modes (proposal) | 280 [273, 286] | 308 [300, 316] | 331 [322, 340] | 347 [337, 357] |
| IMM, CV + CT (7 modes) | 245 [238, 251] | 253 [245, 260] | 259 [252, 265] | 247 [240, 254] |
| Upper bound (known maneuvers) | 127 [119, 134] | 129 [121, 137] | 122 [114, 131] | 112 [105, 119] |
| GRU, seed 1 | 58612247003608842240 [394220839761, 106494137747115950080] | 481832503320051070271488 [204388, 859301240374774860873728] | 23989446742862605582336 [5604420, 42914674153246448156672] | 50135743535337875439616 [1662331925256091, 94285400727676256256000] |
| GRU, seed 2 | 679 [622, 736] | 712 [588, 875] | 615 [543, 699] | 14705952 [607, 26384929] |
| GRU, seed 3 | 35864711 [9834, 64424117] | 201274786985 [1853, 359945121838] | 74255168 [43465, 132412158] | 58889 [516, 105307] |
| Transformer, seed 1 | 292 [283, 302] | 306 [297, 315] | 312 [300, 323] | 322 [309, 334] |
| Transformer, seed 2 | 290 [281, 299] | 297 [288, 306] | 305 [294, 316] | 319 [306, 332] |
| Transformer, seed 3 | 308 [296, 320] | 315 [303, 325] | 320 [306, 334] | 337 [322, 351] |

## test_e

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, low q | 932 [929, 936] | 112 [109, 116] | 1226 [1221, 1232] | 1009 [1005, 1014] | 42 | 1777 [1769, 1787] | 60 | 64 [62, 64] |
| KF, high q | 212 [210, 214] | 189 [186, 192] | 254 [249, 259] | 194 [192, 197] | 33 | 279 [275, 296] | 52 | 2 [2, 2] |
| KF, best q | 221 [219, 223] | 218 [215, 221] | 232 [228, 236] | 216 [214, 219] | 29 | 250 [246, 267] | 52 | 2 [2, 2] |
| IMM, 2 CV modes (proposal) | 190 [188, 193] | 139 [136, 143] | 252 [247, 256] | 172 [169, 175] | 133 | 336 [321, 351] | 18 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 164 [162, 166] | 122 [119, 126] | 203 [198, 207] | 159 [156, 161] | 622 | 302 [291, 318] | 14 | 2 [2, 2] |
| Upper bound (known maneuvers) | 76 [74, 79] | 107 [103, 111] | 78 [75, 81] | 45 [43, 47] | 31 | 122 [115, 129] | -58 | 2 [2, 2] |
| GRU, seed 1 | 144 [142, 146] | 120 [116, 124] | 179 [175, 184] | 132 [129, 135] | 319 | 274 [260, 288] | 14 | 2 [2, 2] |
| GRU, seed 2 | 145 [143, 148] | 121 [117, 126] | 180 [175, 184] | 134 [131, 137] | 292 | 276 [262, 290] | 14 | 2 [2, 2] |
| GRU, seed 3 | 145 [142, 147] | 121 [116, 125] | 180 [175, 184] | 132 [129, 135] | 376 | 277 [263, 291] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 147 [144, 149] | 121 [116, 125] | 182 [177, 186] | 136 [133, 139] | 757 | 281 [266, 296] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 146 [144, 149] | 122 [118, 127] | 181 [176, 185] | 135 [132, 138] | 736 | 278 [262, 292] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 147 [145, 149] | 122 [117, 126] | 181 [177, 185] | 137 [134, 140] | 756 | 276 [262, 291] | 14 | 2 [2, 2] |

Turn from 120 s to 180 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 326.7 m = 1.5 x 217.8 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 144.7 [144.1, 145.4] | 120.5 [119.8, 121.2] | 179.6 [179.4, 179.8] | 132.8 [131.9, 134.3] | 275.5 [273.7, 277.1] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 146.5 [146.2, 146.8] | 121.5 [120.7, 122.2] | 181.0 [180.5, 181.6] | 135.7 [134.8, 136.6] | 278.4 [276.2, 281.1] | 2 [2, 2] |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | -17 [-18, -16] | -2 [-4, +0] (n.s.) | -21 [-23, -20] | -23 [-25, -21] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | -18 [-19, -16] | -0 [-2, +2] (n.s.) | -22 [-24, -20] | -24 [-26, -22] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | -17 [-18, -16] | -1 [-3, +1] (n.s.) | -22 [-24, -20] | -22 [-24, -20] |
| Transformer, seed 1 | GRU, seed 1 | +3 [+2, +3] | +1 [-1, +3] (n.s.) | +2 [+1, +3] | +4 [+2, +5] |
| Transformer, seed 2 | GRU, seed 2 | +1 [-0, +2] (n.s.) | +1 [-1, +3] (n.s.) | +1 [-0, +2] (n.s.) | +0 [-1, +2] (n.s.) |
| Transformer, seed 3 | GRU, seed 3 | +2 [+1, +3] | +1 [-1, +3] (n.s.) | +1 [+0, +2] | +4 [+3, +6] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | -20 [-21, -18] | -3 [-4, -1] | -23 [-25, -22] | -27 [-29, -24] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | -18 [-20, -17] | -1 [-3, +1] (n.s.) | -23 [-25, -21] | -24 [-27, -22] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | -19 [-20, -18] | -2 [-4, +0] (n.s.) | -23 [-25, -21] | -26 [-28, -24] |
| Transformer, seed 1 | KF, best q | -75 [-76, -73] | -97 [-101, -93] | -50 [-53, -47] | -80 [-83, -78] |
| Transformer, seed 2 | KF, best q | -75 [-77, -73] | -96 [-100, -91] | -51 [-54, -48] | -81 [-84, -79] |
| Transformer, seed 3 | KF, best q | -74 [-76, -73] | -96 [-100, -92] | -51 [-54, -48] | -79 [-82, -77] |
| GRU, seed 1 | KF, best q | -77 [-79, -75] | -98 [-102, -94] | -52 [-56, -49] | -84 [-87, -81] |
| GRU, seed 2 | KF, best q | -76 [-78, -74] | -97 [-100, -93] | -52 [-55, -49] | -82 [-85, -79] |
| GRU, seed 3 | KF, best q | -77 [-79, -75] | -97 [-101, -94] | -52 [-55, -49] | -84 [-87, -81] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | better (-17.2 m, -10.5 %) | indistinguishable (-0.8 m, -0.6 %) | better (-21.7 m, -10.7 %) | better (-22.9 m, -14.4 %) |
| Transformer vs GRU | 3 | indistinguishable (+1.9 m, +1.3 %) | indistinguishable (+1.0 m, +0.8 %) | indistinguishable (+1.4 m, +0.8 %) | indistinguishable (+2.9 m, +2.2 %) |
| GRU vs IMM (7 modes) | 3 | better (-19.0 m, -11.6 %) | indistinguishable (-1.8 m, -1.4 %) | better (-23.1 m, -11.4 %) | better (-25.8 m, -16.2 %) |
| Transformer vs KF, best q | 3 | better (-74.6 m, -33.7 %) | better (-96.3 m, -44.2 %) | better (-50.9 m, -21.9 %) | better (-80.3 m, -37.2 %) |
| GRU vs KF, best q | 3 | better (-76.5 m, -34.6 %) | better (-97.3 m, -44.7 %) | better (-52.3 m, -22.5 %) | better (-83.1 m, -38.5 %) |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|
| KF, low q | -492 | 95 | -646 | -464 |
| KF, high q | 7 | 26 | -14 | 13 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | 21 | 71 | -13 | 26 |
| IMM, CV + CT (7 modes) | 40 | 86 | 19 | 34 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| GRU, seed 1 | 53 | 88 | 34 | 49 |
| GRU, seed 2 | 52 | 87 | 34 | 48 |
| GRU, seed 3 | 53 | 88 | 34 | 49 |
| Transformer, seed 1 | 52 | 87 | 33 | 47 |
| Transformer, seed 2 | 52 | 86 | 33 | 47 |
| Transformer, seed 3 | 51 | 87 | 33 | 46 |
| GRU (3 seeds) | 53 | 88 | 34 | 49 |
| Transformer (3 seeds) | 52 | 87 | 33 | 47 |
