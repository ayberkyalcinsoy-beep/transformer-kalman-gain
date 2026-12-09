# Run 2026-12-09_real_adapted_validation_v2

- Config: Phase 6: the synthetic-only and the adapted methods on the real validation days
- Git commit: 242f3853d3923ea0cd9e2d31e7fb6cf11a2bde99
- Created: 2026-12-09T06:56:26+00:00

## real_validation

161 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 408 [360, 458] | 157 [148, 166] | 789 [690, 875] | 672 [603, 740] | 39 |
| KF, high q | 193 [190, 195] | 189 [187, 192] | 208 [201, 214] | 191 [185, 197] | 28 |
| KF, best q | 217 [215, 219] | 217 [214, 219] | 219 [214, 225] | 215 [209, 220] | 37 |
| IMM, 2 CV modes (proposal) | 162 [159, 166] | 145 [142, 148] | 210 [203, 217] | 188 [182, 195] | 149 |
| IMM, CV + CT (7 modes) | 152 [148, 155] | 134 [131, 138] | 195 [188, 201] | 186 [180, 194] | 627 |
| GRU, seed 1 | 173 [165, 182] | 157 [147, 168] | 210 [197, 224] | 212 [198, 226] | 288 |
| GRU, seed 2 | 176 [167, 186] | 160 [150, 172] | 212 [199, 225] | 215 [201, 230] | 306 |
| GRU, seed 3 | 177 [167, 187] | 159 [149, 171] | 215 [200, 230] | 219 [204, 236] | 294 |
| Transformer, seed 1 | 158 [152, 163] | 141 [135, 148] | 197 [188, 206] | 194 [184, 204] | 885 |
| Transformer, seed 2 | 159 [154, 165] | 143 [137, 149] | 198 [189, 208] | 196 [186, 208] | 874 |
| Transformer, seed 3 | 157 [151, 163] | 140 [134, 146] | 197 [188, 206] | 194 [184, 205] | 834 |
| KF, best q (real) | 180 [176, 185] | 164 [162, 167] | 236 [221, 250] | 188 [181, 195] | 39 |
| IMM, CV + CT (7 modes, real) | 147 [144, 151] | 134 [130, 138] | 184 [176, 191] | 172 [165, 179] | 852 |
| GRU, fine-tuned, seed 1 | 153 [150, 156] | 140 [137, 143] | 186 [178, 193] | 180 [174, 187] | 300 |
| GRU, fine-tuned, seed 2 | 155 [152, 158] | 143 [139, 146] | 186 [179, 193] | 181 [175, 188] | 317 |
| GRU, fine-tuned, seed 3 | 151 [147, 154] | 138 [134, 141] | 184 [176, 192] | 177 [170, 184] | 310 |
| Transformer, fine-tuned, seed 1 | 150 [147, 154] | 136 [133, 140] | 186 [178, 193] | 182 [175, 190] | 905 |
| Transformer, fine-tuned, seed 2 | 150 [146, 154] | 135 [132, 139] | 186 [178, 193] | 181 [173, 189] | 892 |
| Transformer, fine-tuned, seed 3 | 150 [146, 153] | 136 [132, 140] | 184 [177, 191] | 181 [173, 189] | 888 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 175.1 [173.0, 176.6] | 158.9 [157.0, 160.2] | 212.4 [210.2, 215.4] | 215.4 [211.8, 219.4] |
| Transformer (3 seeds) | 3 | 157.9 [156.9, 159.1] | 141.3 [140.1, 142.6] | 197.5 [197.0, 198.5] | 194.7 [193.9, 196.3] |
| GRU, fine-tuned (3 seeds) | 3 | 152.8 [150.7, 154.8] | 140.2 [137.9, 142.6] | 185.3 [184.1, 186.1] | 179.5 [176.9, 181.3] |
| Transformer, fine-tuned (3 seeds) | 3 | 150.1 [149.9, 150.5] | 135.8 [135.4, 136.1] | 185.1 [184.1, 185.7] | 181.4 [181.0, 182.0] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 71.10 | 7.36 | 325.97 | 117.94 |
| KF, high q | 2.35 | 2.20 | 3.08 | 2.29 |
| KF, best q | 2.21 | 2.19 | 2.33 | 2.16 |
| IMM, 2 CV modes (proposal) | 2.60 | 2.13 | 4.52 | 2.86 |
| IMM, CV + CT (7 modes) | 4.75 | 4.62 | 5.43 | 4.55 |
| KF, best q (real) | 3.19 | 2.31 | 7.15 | 3.13 |
| IMM, CV + CT (7 modes, real) | 7.11 | 7.21 | 7.55 | 5.71 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, fine-tuned, seed 1 | IMM, CV + CT (7 modes, real) | +3 [+2, +5] | +2 [+1, +4] | +2 [-3, +6] (n.s.) | +10 [+6, +14] |
| Transformer, fine-tuned, seed 2 | IMM, CV + CT (7 modes, real) | +3 [+1, +4] | +2 [+0, +3] | +2 [-3, +6] (n.s.) | +9 [+5, +13] |
| Transformer, fine-tuned, seed 3 | IMM, CV + CT (7 modes, real) | +3 [+1, +4] | +2 [+1, +4] | +0 [-5, +4] (n.s.) | +9 [+5, +12] |
| Transformer, fine-tuned, seed 1 | GRU, fine-tuned, seed 1 | -3 [-4, -1] | -4 [-6, -2] | -0 [-3, +2] (n.s.) | +2 [-2, +6] (n.s.) |
| Transformer, fine-tuned, seed 2 | GRU, fine-tuned, seed 2 | -5 [-6, -3] | -7 [-9, -5] | -0 [-3, +3] (n.s.) | -0 [-5, +4] (n.s.) |
| Transformer, fine-tuned, seed 3 | GRU, fine-tuned, seed 3 | -1 [-2, +1] (n.s.) | -2 [-4, -0] | -0 [-3, +3] (n.s.) | +4 [+0, +8] |
| GRU, fine-tuned, seed 1 | IMM, CV + CT (7 modes, real) | +6 [+4, +7] | +6 [+4, +8] | +2 [-3, +7] (n.s.) | +8 [+4, +12] |
| GRU, fine-tuned, seed 2 | IMM, CV + CT (7 modes, real) | +7 [+6, +9] | +9 [+7, +11] | +2 [-3, +7] (n.s.) | +9 [+6, +13] |
| GRU, fine-tuned, seed 3 | IMM, CV + CT (7 modes, real) | +3 [+2, +5] | +4 [+2, +6] | +0 [-4, +5] (n.s.) | +5 [+1, +8] |
| Transformer, fine-tuned, seed 1 | Transformer, seed 1 | -7 [-10, -4] | -5 [-9, -1] | -11 [-16, -7] | -12 [-17, -7] |
| Transformer, fine-tuned, seed 2 | Transformer, seed 2 | -9 [-12, -7] | -7 [-11, -4] | -13 [-17, -9] | -15 [-21, -10] |
| Transformer, fine-tuned, seed 3 | Transformer, seed 3 | -7 [-10, -4] | -4 [-8, -1] | -13 [-18, -8] | -13 [-19, -7] |
| GRU, fine-tuned, seed 1 | GRU, seed 1 | -20 [-28, -13] | -17 [-27, -8] | -24 [-36, -13] | -31 [-44, -20] |
| GRU, fine-tuned, seed 2 | GRU, seed 2 | -21 [-29, -14] | -18 [-28, -9] | -26 [-37, -15] | -34 [-46, -22] |
| GRU, fine-tuned, seed 3 | GRU, seed 3 | -26 [-34, -18] | -22 [-32, -13] | -31 [-45, -19] | -43 [-57, -29] |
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
| Fine-tuned transformer vs IMM (7 modes, real) | 3 | worse (+2.7 m, +1.8 %) | worse (+2.0 m, +1.5 %) | indistinguishable (+1.3 m, +0.7 %) | worse (+9.1 m, +5.3 %) |
| Fine-tuned transformer vs fine-tuned GRU | 3 | indistinguishable (-2.8 m, -1.8 %) | better (-4.4 m, -3.1 %) | indistinguishable (-0.2 m, -0.1 %) | indistinguishable (+1.8 m, +1.0 %) |
| Fine-tuned GRU vs IMM (7 modes, real) | 3 | worse (+5.5 m, +3.7 %) | worse (+6.4 m, +4.8 %) | indistinguishable (+1.5 m, +0.8 %) | worse (+7.2 m, +4.2 %) |
| Fine-tuned transformer vs transformer | 3 | better (-7.8 m, -4.9 %) | better (-5.4 m, -3.8 %) | better (-12.4 m, -6.3 %) | better (-13.3 m, -6.9 %) |
| Fine-tuned GRU vs GRU | 3 | better (-22.3 m, -12.7 %) | better (-18.7 m, -11.7 %) | better (-27.1 m, -12.7 %) | better (-35.8 m, -16.6 %) |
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
| KF, best q (real) | 272 [259, 285] | 339 [303, 371] | 479 [nan, nan] | 549 [nan, nan] |
| IMM, CV + CT (7 modes, real) | 195 [181, 210] | 201 [183, 221] | 278 [nan, nan] | 282 [nan, nan] |
| GRU, fine-tuned, seed 1 | 187 [172, 202] | 208 [184, 234] | 240 [nan, nan] | 227 [nan, nan] |
| GRU, fine-tuned, seed 2 | 188 [173, 203] | 212 [188, 233] | 241 [nan, nan] | 216 [nan, nan] |
| GRU, fine-tuned, seed 3 | 189 [176, 202] | 211 [183, 241] | 237 [nan, nan] | 245 [nan, nan] |
| Transformer, fine-tuned, seed 1 | 188 [176, 202] | 208 [182, 235] | 222 [nan, nan] | 231 [nan, nan] |
| Transformer, fine-tuned, seed 2 | 186 [173, 200] | 205 [178, 233] | 220 [nan, nan] | 231 [nan, nan] |
| Transformer, fine-tuned, seed 3 | 186 [173, 200] | 206 [182, 228] | 222 [nan, nan] | 220 [nan, nan] |
