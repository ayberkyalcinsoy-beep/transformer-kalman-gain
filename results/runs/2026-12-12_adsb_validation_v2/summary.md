# Run 2026-12-12_adsb_validation_v2

- Config: Phase 6 addendum: the synthetic-only and the adapted methods on the adsb.lol validation day (2026-12-02)
- Git commit: f344269f88e228bd66ec5fae6897a54be7797e41
- Created: 2026-12-12T07:44:01+00:00

## adsb_validation

3311 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 303 [297, 310] | 176 [174, 178] | 520 [502, 539] | 605 [594, 617] | 35 |
| KF, high q | 191 [190, 191] | 189 [188, 189] | 206 [205, 208] | 195 [193, 196] | 33 |
| KF, best q | 216 [216, 217] | 216 [215, 216] | 220 [218, 221] | 217 [216, 218] | 29 |
| IMM, 2 CV modes (proposal) | 160 [160, 161] | 148 [147, 148] | 208 [206, 210] | 198 [197, 200] | 105 |
| IMM, CV + CT (7 modes) | 159 [158, 160] | 147 [146, 148] | 198 [196, 200] | 201 [199, 202] | 526 |
| GRU, seed 1 | 249 [246, 253] | 241 [237, 244] | 279 [275, 284] | 280 [276, 285] | 206 |
| GRU, seed 2 | 248 [245, 251] | 240 [236, 243] | 279 [275, 284] | 275 [271, 280] | 192 |
| GRU, seed 3 | 255 [252, 259] | 247 [243, 251] | 285 [281, 290] | 285 [281, 290] | 198 |
| Transformer, seed 1 | 193 [192, 195] | 183 [182, 185] | 226 [223, 229] | 230 [228, 233] | 774 |
| Transformer, seed 2 | 193 [191, 194] | 182 [180, 184] | 226 [223, 229] | 232 [229, 234] | 905 |
| Transformer, seed 3 | 189 [187, 190] | 178 [177, 180] | 222 [219, 225] | 227 [225, 230] | 691 |
| KF, best q (real) | 174 [173, 175] | 164 [164, 165] | 224 [221, 226] | 195 [193, 197] | 24 |
| IMM, CV + CT (7 modes, real) | 158 [157, 159] | 149 [148, 150] | 194 [192, 196] | 188 [187, 190] | 493 |
| GRU, fine-tuned, seed 1 | 162 [161, 162] | 150 [149, 151] | 198 [196, 200] | 200 [198, 202] | 220 |
| GRU, fine-tuned, seed 2 | 163 [162, 164] | 152 [151, 153] | 199 [197, 201] | 198 [197, 200] | 192 |
| GRU, fine-tuned, seed 3 | 158 [158, 159] | 147 [146, 147] | 198 [196, 199] | 197 [196, 199] | 194 |
| Transformer, fine-tuned, seed 1 | 160 [159, 161] | 148 [147, 149] | 196 [194, 198] | 200 [198, 202] | 607 |
| Transformer, fine-tuned, seed 2 | 159 [158, 160] | 147 [146, 148] | 196 [194, 198] | 200 [198, 202] | 486 |
| Transformer, fine-tuned, seed 3 | 158 [157, 159] | 146 [146, 147] | 195 [193, 197] | 198 [196, 200] | 502 |
| KF, best q (adsb.lol) | 172 [171, 173] | 158 [157, 158] | 237 [234, 240] | 205 [203, 207] | 23 |
| IMM, CV + CT (7 modes, adsb.lol) | 152 [152, 153] | 141 [140, 142] | 198 [196, 200] | 185 [183, 187] | 447 |
| GRU, adsb.lol, seed 1 | 144 [143, 145] | 131 [130, 132] | 192 [190, 194] | 183 [181, 185] | 183 |
| GRU, adsb.lol, seed 2 | 144 [143, 145] | 131 [130, 132] | 193 [191, 195] | 183 [181, 184] | 182 |
| GRU, adsb.lol, seed 3 | 144 [143, 145] | 131 [130, 132] | 193 [191, 195] | 183 [181, 184] | 181 |
| Transformer, adsb.lol, seed 1 | 145 [144, 145] | 131 [130, 132] | 194 [192, 196] | 183 [181, 185] | 446 |
| Transformer, adsb.lol, seed 2 | 144 [143, 145] | 131 [130, 131] | 194 [192, 196] | 184 [182, 185] | 510 |
| Transformer, adsb.lol, seed 3 | 144 [143, 145] | 131 [130, 131] | 193 [191, 195] | 184 [182, 185] | 470 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 250.9 [248.0, 255.3] | 242.6 [239.9, 247.0] | 281.3 [279.3, 285.2] | 280.1 [275.4, 284.9] |
| Transformer (3 seeds) | 3 | 191.7 [188.8, 193.5] | 181.2 [178.3, 183.4] | 224.6 [222.0, 225.9] | 229.7 [227.2, 231.6] |
| GRU, fine-tuned (3 seeds) | 3 | 160.9 [158.3, 162.8] | 149.6 [146.6, 152.2] | 198.2 [197.5, 198.8] | 198.6 [197.3, 200.1] |
| Transformer, fine-tuned (3 seeds) | 3 | 159.0 [158.1, 159.7] | 147.3 [146.4, 148.1] | 196.0 [195.3, 196.4] | 199.4 [197.9, 200.3] |
| GRU, adsb.lol (3 seeds) | 3 | 144.2 [144.1, 144.3] | 130.9 [130.8, 131.0] | 192.8 [192.5, 193.1] | 182.7 [182.6, 183.0] |
| Transformer, adsb.lol (3 seeds) | 3 | 144.3 [144.2, 144.5] | 130.8 [130.5, 131.1] | 193.8 [193.4, 194.2] | 183.4 [182.8, 183.7] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 39.46 | 6.46 | 234.37 | 120.01 |
| KF, high q | 2.23 | 2.12 | 3.19 | 2.29 |
| KF, best q | 2.17 | 2.15 | 2.35 | 2.18 |
| IMM, 2 CV modes (proposal) | 2.43 | 1.94 | 6.14 | 3.04 |
| IMM, CV + CT (7 modes) | 3.60 | 3.26 | 6.27 | 3.99 |
| KF, best q (real) | 2.72 | 2.14 | 7.36 | 3.26 |
| IMM, CV + CT (7 modes, real) | 4.68 | 4.34 | 8.41 | 4.31 |
| KF, best q (adsb.lol) | 3.07 | 2.17 | 10.18 | 4.06 |
| IMM, CV + CT (7 modes, adsb.lol) | 3.53 | 2.89 | 8.96 | 3.96 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, adsb.lol, seed 1 | IMM, CV + CT (7 modes, adsb.lol) | -8 [-8, -8] | -10 [-10, -9] | -4 [-5, -3] | -2 [-3, -1] |
| Transformer, adsb.lol, seed 2 | IMM, CV + CT (7 modes, adsb.lol) | -8 [-9, -8] | -10 [-11, -10] | -4 [-5, -3] | -1 [-2, -0] |
| Transformer, adsb.lol, seed 3 | IMM, CV + CT (7 modes, adsb.lol) | -8 [-8, -8] | -10 [-11, -10] | -5 [-6, -4] | -1 [-2, -0] |
| Transformer, adsb.lol, seed 1 | GRU, adsb.lol, seed 1 | +0 [+0, +1] | +0 [-0, +0] (n.s.) | +2 [+1, +2] | -0 [-1, +0] (n.s.) |
| Transformer, adsb.lol, seed 2 | GRU, adsb.lol, seed 2 | +0 [-0, +0] (n.s.) | -0 [-1, -0] | +1 [+0, +1] | +1 [+0, +2] |
| Transformer, adsb.lol, seed 3 | GRU, adsb.lol, seed 3 | +0 [-0, +0] (n.s.) | -0 [-1, +0] (n.s.) | +0 [-0, +1] (n.s.) | +1 [+1, +2] |
| GRU, adsb.lol, seed 1 | IMM, CV + CT (7 modes, adsb.lol) | -8 [-8, -8] | -10 [-10, -10] | -6 [-7, -4] | -2 [-3, -1] |
| GRU, adsb.lol, seed 2 | IMM, CV + CT (7 modes, adsb.lol) | -8 [-9, -8] | -10 [-11, -10] | -5 [-6, -4] | -2 [-3, -1] |
| GRU, adsb.lol, seed 3 | IMM, CV + CT (7 modes, adsb.lol) | -8 [-9, -8] | -10 [-10, -10] | -5 [-6, -4] | -2 [-3, -1] |
| Transformer, adsb.lol, seed 1 | Transformer, fine-tuned, seed 1 | -15 [-16, -15] | -17 [-17, -16] | -2 [-4, -1] | -17 [-18, -16] |
| Transformer, adsb.lol, seed 2 | Transformer, fine-tuned, seed 2 | -15 [-16, -15] | -17 [-17, -16] | -3 [-4, -1] | -17 [-18, -15] |
| Transformer, adsb.lol, seed 3 | Transformer, fine-tuned, seed 3 | -14 [-14, -13] | -16 [-16, -15] | -2 [-3, -0] | -14 [-16, -13] |
| GRU, adsb.lol, seed 1 | GRU, fine-tuned, seed 1 | -17 [-18, -17] | -19 [-20, -19] | -6 [-7, -4] | -17 [-18, -16] |
| GRU, adsb.lol, seed 2 | GRU, fine-tuned, seed 2 | -19 [-19, -18] | -21 [-22, -21] | -6 [-7, -4] | -16 [-17, -15] |
| GRU, adsb.lol, seed 3 | GRU, fine-tuned, seed 3 | -14 [-15, -14] | -16 [-16, -15] | -4 [-6, -3] | -15 [-16, -14] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| adsb.lol transformer vs IMM (7 modes, adsb.lol) | 3 | better (-8.1 m, -5.3 %) | better (-10.2 m, -7.2 %) | better (-4.2 m, -2.1 %) | better (-1.4 m, -0.8 %) |
| adsb.lol transformer vs adsb.lol GRU | 3 | indistinguishable (+0.1 m, +0.1 %) | indistinguishable (-0.1 m, -0.1 %) | indistinguishable (+1.0 m, +0.5 %) | indistinguishable (+0.6 m, +0.4 %) |
| adsb.lol GRU vs IMM (7 modes, adsb.lol) | 3 | better (-8.2 m, -5.4 %) | better (-10.0 m, -7.1 %) | better (-5.2 m, -2.6 %) | better (-2.0 m, -1.1 %) |
| adsb.lol transformer vs fine-tuned transformer | 3 | better (-14.7 m, -9.2 %) | better (-16.5 m, -11.2 %) | better (-2.2 m, -1.1 %) | better (-16.0 m, -8.0 %) |
| adsb.lol GRU vs fine-tuned GRU | 3 | better (-16.7 m, -10.4 %) | better (-18.7 m, -12.5 %) | better (-5.4 m, -2.7 %) | better (-15.9 m, -8.0 %) |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 15590 | 2273 | 31 | 2 |
| KF, low q | 572 [548, 595] | 788 [736, 836] | 840 [580, 1039] | 1488 [nan, nan] |
| KF, high q | 211 [209, 214] | 219 [212, 226] | 182 [154, 205] | 108 [nan, nan] |
| KF, best q | 220 [218, 223] | 221 [215, 226] | 194 [168, 216] | 214 [nan, nan] |
| IMM, 2 CV modes (proposal) | 218 [216, 221] | 233 [226, 240] | 184 [152, 209] | 131 [nan, nan] |
| IMM, CV + CT (7 modes) | 205 [202, 207] | 207 [201, 213] | 161 [132, 187] | 120 [nan, nan] |
| GRU, seed 1 | 286 [280, 292] | 317 [305, 329] | 297 [259, 330] | 336 [nan, nan] |
| GRU, seed 2 | 287 [281, 293] | 323 [311, 335] | 326 [281, 367] | 271 [nan, nan] |
| GRU, seed 3 | 293 [287, 299] | 324 [313, 336] | 314 [268, 357] | 246 [nan, nan] |
| Transformer, seed 1 | 233 [229, 237] | 253 [244, 262] | 232 [196, 265] | 279 [nan, nan] |
| Transformer, seed 2 | 232 [229, 236] | 251 [242, 260] | 229 [197, 262] | 262 [nan, nan] |
| Transformer, seed 3 | 229 [225, 233] | 245 [237, 253] | 227 [195, 254] | 243 [nan, nan] |
| KF, best q (real) | 239 [235, 243] | 264 [254, 274] | 207 [167, 239] | 150 [nan, nan] |
| IMM, CV + CT (7 modes, real) | 202 [199, 204] | 208 [202, 215] | 148 [122, 170] | 112 [nan, nan] |
| GRU, fine-tuned, seed 1 | 205 [202, 208] | 218 [212, 225] | 170 [149, 190] | 249 [nan, nan] |
| GRU, fine-tuned, seed 2 | 206 [203, 208] | 223 [216, 231] | 178 [155, 198] | 181 [nan, nan] |
| GRU, fine-tuned, seed 3 | 205 [202, 207] | 216 [210, 223] | 173 [145, 197] | 174 [nan, nan] |
| Transformer, fine-tuned, seed 1 | 203 [200, 206] | 214 [208, 221] | 179 [151, 202] | 227 [nan, nan] |
| Transformer, fine-tuned, seed 2 | 203 [200, 206] | 214 [208, 221] | 180 [152, 209] | 227 [nan, nan] |
| Transformer, fine-tuned, seed 3 | 202 [199, 205] | 212 [206, 219] | 175 [152, 195] | 173 [nan, nan] |
| KF, best q (adsb.lol) | 256 [251, 261] | 288 [276, 299] | 226 [180, 265] | 205 [nan, nan] |
| IMM, CV + CT (7 modes, adsb.lol) | 209 [206, 212] | 233 [225, 241] | 172 [142, 199] | 103 [nan, nan] |
| GRU, adsb.lol, seed 1 | 201 [198, 204] | 215 [207, 221] | 182 [145, 215] | 130 [nan, nan] |
| GRU, adsb.lol, seed 2 | 201 [198, 204] | 215 [208, 222] | 169 [133, 205] | 150 [nan, nan] |
| GRU, adsb.lol, seed 3 | 202 [199, 205] | 216 [209, 223] | 174 [139, 208] | 105 [nan, nan] |
| Transformer, adsb.lol, seed 1 | 204 [200, 207] | 216 [209, 223] | 175 [140, 208] | 138 [nan, nan] |
| Transformer, adsb.lol, seed 2 | 202 [200, 205] | 216 [209, 223] | 175 [140, 209] | 166 [nan, nan] |
| Transformer, adsb.lol, seed 3 | 202 [199, 205] | 216 [209, 223] | 173 [141, 206] | 168 [nan, nan] |
