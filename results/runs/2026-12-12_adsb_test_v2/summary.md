# Run 2026-12-12_adsb_test_v2

- Config: Phase 6 addendum: the synthetic-only and the adapted methods on the adsb.lol test day (2026-12-09)
- Git commit: 646956c533585e064a5c503a2e6980eceb6088b7
- Created: 2026-12-12T07:47:24+00:00

## adsb_test

3290 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 311 [304, 317] | 179 [177, 181] | 529 [512, 545] | 615 [602, 627] | 27 |
| KF, high q | 191 [191, 192] | 189 [188, 189] | 208 [206, 210] | 194 [192, 195] | 23 |
| KF, best q | 216 [216, 217] | 216 [215, 216] | 221 [219, 223] | 217 [215, 218] | 24 |
| IMM, 2 CV modes (proposal) | 161 [160, 162] | 148 [148, 149] | 209 [208, 211] | 196 [194, 198] | 97 |
| IMM, CV + CT (7 modes) | 160 [159, 160] | 147 [146, 148] | 201 [199, 203] | 199 [197, 201] | 454 |
| GRU, seed 1 | 256 [252, 259] | 247 [242, 251] | 284 [279, 288] | 289 [284, 293] | 190 |
| GRU, seed 2 | 251 [248, 254] | 242 [239, 246] | 280 [275, 284] | 284 [279, 288] | 183 |
| GRU, seed 3 | 261 [257, 264] | 252 [248, 256] | 288 [283, 292] | 290 [285, 294] | 183 |
| Transformer, seed 1 | 196 [195, 198] | 184 [182, 185] | 236 [232, 239] | 239 [236, 242] | 468 |
| Transformer, seed 2 | 196 [194, 198] | 182 [180, 184] | 236 [233, 239] | 243 [240, 246] | 470 |
| Transformer, seed 3 | 192 [191, 194] | 179 [177, 181] | 232 [229, 235] | 237 [234, 240] | 562 |
| KF, best q (real) | 175 [174, 175] | 165 [164, 165] | 227 [224, 230] | 194 [192, 196] | 26 |
| IMM, CV + CT (7 modes, real) | 158 [158, 159] | 148 [147, 149] | 197 [195, 199] | 187 [185, 189] | 507 |
| GRU, fine-tuned, seed 1 | 164 [163, 165] | 152 [151, 153] | 203 [201, 205] | 200 [199, 202] | 217 |
| GRU, fine-tuned, seed 2 | 165 [164, 166] | 154 [153, 155] | 203 [201, 205] | 199 [197, 201] | 193 |
| GRU, fine-tuned, seed 3 | 160 [159, 161] | 148 [147, 149] | 201 [199, 203] | 198 [196, 200] | 202 |
| Transformer, fine-tuned, seed 1 | 162 [161, 163] | 149 [148, 150] | 203 [201, 205] | 205 [203, 207] | 482 |
| Transformer, fine-tuned, seed 2 | 163 [162, 164] | 149 [148, 149] | 205 [203, 208] | 209 [207, 211] | 467 |
| Transformer, fine-tuned, seed 3 | 161 [160, 162] | 148 [147, 148] | 203 [201, 205] | 204 [202, 206] | 572 |
| KF, best q (adsb.lol) | 173 [173, 174] | 158 [158, 159] | 241 [238, 244] | 204 [202, 206] | 24 |
| IMM, CV + CT (7 modes, adsb.lol) | 153 [152, 154] | 141 [141, 142] | 202 [199, 204] | 183 [181, 184] | 451 |
| GRU, adsb.lol, seed 1 | 147 [146, 148] | 133 [132, 134] | 197 [195, 199] | 185 [183, 187] | 183 |
| GRU, adsb.lol, seed 2 | 147 [146, 147] | 132 [132, 133] | 198 [196, 200] | 185 [183, 187] | 179 |
| GRU, adsb.lol, seed 3 | 147 [146, 149] | 132 [132, 133] | 200 [196, 205] | 187 [183, 193] | 183 |
| Transformer, adsb.lol, seed 1 | 147 [146, 148] | 133 [132, 133] | 198 [196, 200] | 185 [183, 187] | 460 |
| Transformer, adsb.lol, seed 2 | 147 [146, 148] | 132 [132, 133] | 198 [196, 200] | 186 [184, 188] | 586 |
| Transformer, adsb.lol, seed 3 | 147 [146, 148] | 132 [132, 133] | 199 [197, 201] | 186 [185, 188] | 464 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 255.8 [251.2, 260.6] | 247.1 [242.3, 252.4] | 283.9 [279.8, 288.0] | 287.3 [283.5, 289.7] |
| Transformer (3 seeds) | 3 | 194.8 [192.1, 196.3] | 181.7 [178.9, 183.7] | 234.3 [231.7, 235.7] | 239.6 [237.4, 242.7] |
| GRU, fine-tuned (3 seeds) | 3 | 163.1 [160.4, 165.0] | 151.4 [148.2, 154.0] | 202.6 [201.3, 203.2] | 199.2 [198.1, 200.4] |
| Transformer, fine-tuned (3 seeds) | 3 | 161.9 [161.0, 162.8] | 148.2 [147.5, 148.7] | 203.9 [202.9, 205.3] | 205.9 [204.0, 209.0] |
| GRU, adsb.lol (3 seeds) | 3 | 147.0 [146.6, 147.2] | 132.6 [132.4, 133.1] | 198.2 [196.7, 200.2] | 185.7 [185.0, 187.0] |
| Transformer, adsb.lol (3 seeds) | 3 | 146.9 [146.8, 146.9] | 132.5 [132.4, 132.7] | 198.4 [198.2, 198.7] | 185.9 [185.0, 186.5] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 41.71 | 6.64 | 242.30 | 121.32 |
| KF, high q | 2.25 | 2.13 | 3.23 | 2.27 |
| KF, best q | 2.18 | 2.16 | 2.38 | 2.17 |
| IMM, 2 CV modes (proposal) | 2.45 | 1.96 | 6.13 | 2.93 |
| IMM, CV + CT (7 modes) | 3.69 | 3.29 | 6.83 | 3.99 |
| KF, best q (real) | 2.76 | 2.15 | 7.51 | 3.20 |
| IMM, CV + CT (7 modes, real) | 4.83 | 4.34 | 9.50 | 4.53 |
| KF, best q (adsb.lol) | 3.14 | 2.18 | 10.42 | 3.99 |
| IMM, CV + CT (7 modes, adsb.lol) | 3.67 | 2.92 | 9.74 | 4.04 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, adsb.lol, seed 1 | IMM, CV + CT (7 modes, adsb.lol) | -6 [-7, -6] | -9 [-9, -8] | -4 [-5, -2] | +2 [+1, +3] |
| Transformer, adsb.lol, seed 2 | IMM, CV + CT (7 modes, adsb.lol) | -6 [-7, -6] | -9 [-9, -9] | -3 [-5, -2] | +3 [+3, +4] |
| Transformer, adsb.lol, seed 3 | IMM, CV + CT (7 modes, adsb.lol) | -6 [-7, -6] | -9 [-9, -9] | -3 [-4, -2] | +4 [+3, +5] |
| Transformer, adsb.lol, seed 1 | GRU, adsb.lol, seed 1 | -0 [-0, +0] (n.s.) | -0 [-1, -0] | +1 [+1, +2] | +0 [-1, +1] (n.s.) |
| Transformer, adsb.lol, seed 2 | GRU, adsb.lol, seed 2 | +0 [-0, +0] (n.s.) | -0 [-0, +0] (n.s.) | +1 [-0, +1] (n.s.) | +1 [+0, +2] |
| Transformer, adsb.lol, seed 3 | GRU, adsb.lol, seed 3 | -0 [-2, +1] (n.s.) | -0 [-0, +0] (n.s.) | -2 [-6, +1] (n.s.) | -1 [-6, +3] (n.s.) |
| GRU, adsb.lol, seed 1 | IMM, CV + CT (7 modes, adsb.lol) | -6 [-7, -6] | -8 [-9, -8] | -5 [-6, -4] | +2 [+1, +3] |
| GRU, adsb.lol, seed 2 | IMM, CV + CT (7 modes, adsb.lol) | -7 [-7, -6] | -9 [-9, -9] | -4 [-5, -3] | +2 [+1, +3] |
| GRU, adsb.lol, seed 3 | IMM, CV + CT (7 modes, adsb.lol) | -6 [-7, -5] | -9 [-9, -9] | -1 [-4, +3] (n.s.) | +4 [+1, +10] |
| Transformer, adsb.lol, seed 1 | Transformer, fine-tuned, seed 1 | -15 [-16, -15] | -16 [-17, -15] | -5 [-7, -4] | -20 [-21, -18] |
| Transformer, adsb.lol, seed 2 | Transformer, fine-tuned, seed 2 | -16 [-17, -15] | -16 [-17, -16] | -7 [-9, -6] | -23 [-24, -21] |
| Transformer, adsb.lol, seed 3 | Transformer, fine-tuned, seed 3 | -14 [-15, -14] | -15 [-16, -15] | -4 [-6, -3] | -17 [-19, -16] |
| GRU, adsb.lol, seed 1 | GRU, fine-tuned, seed 1 | -17 [-17, -16] | -19 [-20, -18] | -6 [-8, -5] | -15 [-17, -14] |
| GRU, adsb.lol, seed 2 | GRU, fine-tuned, seed 2 | -18 [-19, -18] | -22 [-22, -21] | -5 [-7, -4] | -14 [-15, -13] |
| GRU, adsb.lol, seed 3 | GRU, fine-tuned, seed 3 | -13 [-14, -11] | -16 [-16, -15] | -1 [-4, +3] (n.s.) | -11 [-15, -5] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| adsb.lol transformer vs IMM (7 modes, adsb.lol) | 3 | better (-6.4 m, -4.2 %) | better (-8.9 m, -6.3 %) | better (-3.4 m, -1.7 %) | worse (+3.1 m, +1.7 %) |
| adsb.lol transformer vs adsb.lol GRU | 3 | indistinguishable (-0.1 m, -0.0 %) | indistinguishable (-0.2 m, -0.1 %) | indistinguishable (+0.2 m, +0.1 %) | indistinguishable (+0.2 m, +0.1 %) |
| adsb.lol GRU vs IMM (7 modes, adsb.lol) | 3 | better (-6.3 m, -4.1 %) | better (-8.8 m, -6.2 %) | indistinguishable (-3.5 m, -1.7 %) | worse (+2.9 m, +1.6 %) |
| adsb.lol transformer vs fine-tuned transformer | 3 | better (-15.0 m, -9.3 %) | better (-15.8 m, -10.6 %) | better (-5.5 m, -2.7 %) | better (-20.1 m, -9.7 %) |
| adsb.lol GRU vs fine-tuned GRU | 3 | better (-16.1 m, -9.9 %) | better (-18.8 m, -12.4 %) | indistinguishable (-4.3 m, -2.1 %) | better (-13.5 m, -6.8 %) |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 |
|---|---|---|---|
| steps | 17299 | 2705 | 59 |
| KF, low q | 556 [538, 575] | 794 [734, 855] | 1049 [891, 1171] |
| KF, high q | 213 [211, 216] | 224 [217, 232] | 233 [188, 269] |
| KF, best q | 222 [220, 225] | 225 [219, 231] | 214 [190, 239] |
| IMM, 2 CV modes (proposal) | 220 [217, 222] | 235 [227, 242] | 241 [201, 274] |
| IMM, CV + CT (7 modes) | 205 [203, 208] | 212 [205, 219] | 224 [192, 260] |
| GRU, seed 1 | 284 [278, 289] | 331 [317, 344] | 403 [313, 486] |
| GRU, seed 2 | 279 [274, 284] | 336 [322, 349] | 412 [324, 495] |
| GRU, seed 3 | 288 [283, 294] | 333 [320, 345] | 397 [319, 473] |
| Transformer, seed 1 | 238 [235, 242] | 274 [263, 283] | 314 [259, 370] |
| Transformer, seed 2 | 237 [234, 241] | 271 [261, 281] | 307 [255, 363] |
| Transformer, seed 3 | 233 [229, 237] | 270 [260, 281] | 318 [266, 373] |
| KF, best q (real) | 240 [237, 244] | 273 [261, 283] | 318 [244, 374] |
| IMM, CV + CT (7 modes, real) | 202 [199, 205] | 217 [209, 225] | 250 [206, 296] |
| GRU, fine-tuned, seed 1 | 206 [204, 209] | 234 [226, 242] | 291 [238, 344] |
| GRU, fine-tuned, seed 2 | 206 [204, 209] | 238 [230, 247] | 299 [240, 362] |
| GRU, fine-tuned, seed 3 | 205 [202, 207] | 227 [219, 235] | 280 [236, 330] |
| Transformer, fine-tuned, seed 1 | 207 [204, 209] | 232 [224, 240] | 266 [224, 310] |
| Transformer, fine-tuned, seed 2 | 209 [206, 211] | 234 [225, 242] | 266 [225, 310] |
| Transformer, fine-tuned, seed 3 | 206 [203, 209] | 233 [224, 241] | 272 [230, 316] |
| KF, best q (adsb.lol) | 257 [253, 261] | 299 [285, 311] | 359 [277, 421] |
| IMM, CV + CT (7 modes, adsb.lol) | 209 [206, 212] | 250 [239, 260] | 315 [243, 377] |
| GRU, adsb.lol, seed 1 | 203 [201, 206] | 222 [213, 231] | 227 [186, 263] |
| GRU, adsb.lol, seed 2 | 204 [202, 207] | 221 [212, 229] | 230 [183, 269] |
| GRU, adsb.lol, seed 3 | 207 [203, 214] | 233 [215, 258] | 274 [182, 371] |
| Transformer, adsb.lol, seed 1 | 206 [203, 209] | 221 [213, 229] | 219 [179, 260] |
| Transformer, adsb.lol, seed 2 | 205 [202, 208] | 222 [213, 230] | 224 [179, 264] |
| Transformer, adsb.lol, seed 3 | 206 [203, 209] | 223 [215, 232] | 229 [186, 271] |
