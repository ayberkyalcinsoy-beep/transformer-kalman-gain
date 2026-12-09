# Run 2026-12-09_real_validation_v2

- Config: Phase 6: the Phase 5 methods on the real validation days (SAVAN, 9 days)
- Git commit: ab8fe2e4e204d1a3376b2834eb5b12df1df92117
- Created: 2026-12-09T06:35:13+00:00

## real_validation

161 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 408 [360, 458] | 157 [148, 166] | 789 [690, 875] | 672 [603, 740] | 41 |
| KF, high q | 193 [190, 195] | 189 [187, 192] | 208 [201, 214] | 191 [185, 197] | 28 |
| KF, best q | 217 [215, 219] | 217 [214, 219] | 219 [214, 225] | 215 [209, 220] | 27 |
| IMM, 2 CV modes (proposal) | 162 [159, 166] | 145 [142, 148] | 210 [203, 217] | 188 [182, 195] | 177 |
| IMM, CV + CT (7 modes) | 152 [148, 155] | 134 [131, 138] | 195 [188, 201] | 186 [180, 194] | 777 |
| GRU, seed 1 | 173 [165, 182] | 157 [147, 168] | 210 [197, 224] | 212 [198, 226] | 280 |
| GRU, seed 2 | 176 [167, 186] | 160 [150, 172] | 212 [199, 225] | 215 [201, 230] | 291 |
| GRU, seed 3 | 177 [167, 187] | 159 [149, 171] | 215 [200, 230] | 219 [204, 236] | 276 |
| Transformer, seed 1 | 158 [152, 163] | 141 [135, 148] | 197 [188, 206] | 194 [184, 204] | 663 |
| Transformer, seed 2 | 159 [154, 165] | 143 [137, 149] | 198 [189, 208] | 196 [186, 208] | 772 |
| Transformer, seed 3 | 157 [151, 163] | 140 [134, 146] | 197 [188, 206] | 194 [184, 205] | 838 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 175.1 [173.0, 176.6] | 158.9 [157.0, 160.2] | 212.4 [210.2, 215.4] | 215.4 [211.8, 219.4] |
| Transformer (3 seeds) | 3 | 157.9 [156.9, 159.1] | 141.3 [140.1, 142.6] | 197.5 [197.0, 198.5] | 194.7 [193.9, 196.3] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 71.10 | 7.36 | 325.97 | 117.94 |
| KF, high q | 2.35 | 2.20 | 3.08 | 2.29 |
| KF, best q | 2.21 | 2.19 | 2.33 | 2.16 |
| IMM, 2 CV modes (proposal) | 2.60 | 2.13 | 4.52 | 2.86 |
| IMM, CV + CT (7 modes) | 4.75 | 4.62 | 5.43 | 4.55 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, seed 1 | IMM, CV + CT (7 modes) | +6 [+3, +10] | +7 [+3, +12] | +2 [-4, +9] (n.s.) | +7 [+0, +15] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | +8 [+4, +11] | +8 [+5, +13] | +4 [-3, +10] (n.s.) | +10 [+2, +19] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | +5 [+2, +9] | +6 [+2, +10] | +2 [-4, +8] (n.s.) | +8 [+0, +15] |
| Transformer, seed 1 | GRU, seed 1 | -15 [-20, -11] | -16 [-23, -10] | -13 [-21, -6] | -18 [-26, -11] |
| Transformer, seed 2 | GRU, seed 2 | -17 [-22, -12] | -18 [-25, -11] | -13 [-20, -7] | -19 [-26, -11] |
| Transformer, seed 3 | GRU, seed 3 | -20 [-25, -15] | -19 [-27, -13] | -18 [-28, -9] | -26 [-35, -17] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | +21 [+15, +29] | +23 [+15, +33] | +16 [+4, +28] | +25 [+14, +38] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | +24 [+17, +32] | +26 [+18, +36] | +17 [+5, +29] | +28 [+16, +41] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | +25 [+18, +33] | +25 [+17, +35] | +21 [+7, +35] | +33 [+20, +48] |
| Transformer, seed 1 | KF, best q | -59 [-64, -54] | -75 [-81, -69] | -22 [-30, -15] | -21 [-30, -11] |
| Transformer, seed 2 | KF, best q | -58 [-63, -52] | -74 [-80, -68] | -21 [-29, -13] | -18 [-29, -8] |
| Transformer, seed 3 | KF, best q | -60 [-65, -55] | -77 [-82, -70] | -22 [-30, -15] | -21 [-30, -11] |
| GRU, seed 1 | KF, best q | -44 [-52, -35] | -60 [-69, -49] | -9 [-22, +4] (n.s.) | -3 [-16, +11] (n.s.) |
| GRU, seed 2 | KF, best q | -41 [-50, -31] | -56 [-66, -45] | -8 [-20, +5] (n.s.) | +0 [-13, +14] (n.s.) |
| GRU, seed 3 | KF, best q | -40 [-49, -31] | -57 [-67, -46] | -4 [-18, +11] (n.s.) | +5 [-10, +20] (n.s.) |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer vs IMM (7 modes) | 3 | worse (+6.3 m, +4.2 %) | worse (+7.2 m, +5.4 %) | indistinguishable (+2.8 m, +1.5 %) | worse (+8.3 m, +4.4 %) |
| Transformer vs GRU | 3 | better (-17.2 m, -9.9 %) | better (-17.6 m, -11.1 %) | better (-14.9 m, -7.0 %) | better (-20.7 m, -9.6 %) |
| GRU vs IMM (7 modes) | 3 | worse (+23.6 m, +15.5 %) | worse (+24.8 m, +18.5 %) | worse (+17.7 m, +9.1 %) | worse (+28.9 m, +15.5 %) |
| Transformer vs KF, best q | 3 | better (-59.0 m, -27.2 %) | better (-75.4 m, -34.8 %) | better (-21.7 m, -9.9 %) | better (-19.9 m, -9.3 %) |
| GRU vs KF, best q | 3 | better (-41.7 m, -19.2 %) | better (-57.7 m, -26.7 %) | indistinguishable (-6.8 m, -3.1 %) | indistinguishable (+0.8 m, +0.4 %) |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 760 | 331 | 30 | 7 |
| KF, low q | 999 [839, 1123] | 1305 [1130, 1411] | 1266 [nan, nan] | 1206 [nan, nan] |
| KF, high q | 219 [210, 229] | 241 [221, 263] | 342 [nan, nan] | 373 [nan, nan] |
| KF, best q | 222 [211, 234] | 226 [209, 241] | 289 [nan, nan] | 298 [nan, nan] |
| IMM, 2 CV modes (proposal) | 224 [213, 234] | 243 [222, 264] | 319 [nan, nan] | 346 [nan, nan] |
| IMM, CV + CT (7 modes) | 196 [181, 210] | 202 [185, 219] | 232 [nan, nan] | 234 [nan, nan] |
| GRU, seed 1 | 224 [205, 244] | 246 [199, 280] | 266 [nan, nan] | 237 [nan, nan] |
| GRU, seed 2 | 224 [206, 244] | 248 [202, 280] | 273 [nan, nan] | 225 [nan, nan] |
| GRU, seed 3 | 231 [209, 253] | 251 [202, 285] | 274 [nan, nan] | 247 [nan, nan] |
| Transformer, seed 1 | 207 [194, 221] | 226 [190, 256] | 219 [nan, nan] | 242 [nan, nan] |
| Transformer, seed 2 | 206 [192, 220] | 225 [188, 255] | 222 [nan, nan] | 238 [nan, nan] |
| Transformer, seed 3 | 206 [192, 221] | 222 [191, 245] | 211 [nan, nan] | 230 [nan, nan] |
