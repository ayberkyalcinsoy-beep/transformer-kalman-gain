# Run 2026-12-09_real_test_v2

- Config: Phase 6: the synthetic-only and the adapted methods on the real test day (2021-10-07)
- Git commit: 242f3853d3923ea0cd9e2d31e7fb6cf11a2bde99
- Created: 2026-12-09T06:57:17+00:00

## real_test

284 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 347 [326, 367] | 193 [186, 199] | 549 [487, 612] | 627 [592, 661] | 30 |
| KF, high q | 192 [191, 194] | 190 [188, 191] | 208 [203, 213] | 192 [188, 196] | 53 |
| KF, best q | 217 [216, 219] | 217 [215, 218] | 221 [217, 226] | 216 [212, 220] | 34 |
| IMM, 2 CV modes (proposal) | 166 [164, 168] | 151 [149, 153] | 210 [205, 216] | 194 [188, 199] | 154 |
| IMM, CV + CT (7 modes) | 165 [162, 168] | 151 [148, 154] | 199 [194, 205] | 198 [193, 203] | 916 |
| GRU, seed 1 | 270 [258, 280] | 262 [248, 275] | 284 [272, 298] | 294 [278, 310] | 319 |
| GRU, seed 2 | 265 [254, 276] | 257 [244, 270] | 285 [272, 298] | 289 [271, 306] | 349 |
| GRU, seed 3 | 271 [260, 281] | 261 [249, 274] | 292 [279, 307] | 297 [283, 310] | 272 |
| Transformer, seed 1 | 203 [198, 208] | 192 [186, 199] | 231 [222, 240] | 227 [220, 235] | 807 |
| Transformer, seed 2 | 203 [198, 208] | 192 [185, 199] | 230 [221, 239] | 231 [223, 239] | 763 |
| Transformer, seed 3 | 198 [193, 203] | 187 [181, 193] | 227 [218, 235] | 225 [218, 233] | 843 |
| KF, best q (real) | 178 [176, 180] | 166 [164, 168] | 227 [219, 235] | 192 [187, 197] | 39 |
| IMM, CV + CT (7 modes, real) | 163 [161, 166] | 154 [150, 157] | 195 [189, 201] | 183 [178, 188] | 795 |
| GRU, fine-tuned, seed 1 | 167 [165, 170] | 155 [151, 158] | 201 [195, 207] | 196 [191, 202] | 299 |
| GRU, fine-tuned, seed 2 | 170 [167, 173] | 158 [154, 161] | 201 [196, 207] | 197 [192, 203] | 302 |
| GRU, fine-tuned, seed 3 | 165 [162, 168] | 152 [149, 155] | 201 [195, 207] | 193 [188, 198] | 312 |
| Transformer, fine-tuned, seed 1 | 166 [163, 169] | 153 [150, 157] | 197 [191, 204] | 195 [190, 201] | 728 |
| Transformer, fine-tuned, seed 2 | 166 [163, 169] | 153 [150, 157] | 199 [193, 206] | 199 [193, 205] | 755 |
| Transformer, fine-tuned, seed 3 | 165 [162, 167] | 152 [149, 155] | 197 [191, 203] | 194 [189, 199] | 819 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 268.4 [265.1, 270.7] | 260.0 [256.8, 261.8] | 287.2 [284.4, 292.4] | 293.1 [288.5, 296.8] |
| Transformer (3 seeds) | 3 | 201.3 [198.2, 203.0] | 190.7 [187.2, 192.5] | 229.0 [226.6, 230.6] | 227.9 [225.5, 230.8] |
| GRU, fine-tuned (3 seeds) | 3 | 167.3 [164.9, 169.6] | 154.8 [151.9, 157.7] | 201.0 [200.8, 201.4] | 195.5 [193.0, 197.1] |
| Transformer, fine-tuned (3 seeds) | 3 | 165.6 [164.6, 166.5] | 152.8 [152.1, 153.3] | 197.6 [196.5, 199.1] | 196.0 [193.8, 198.8] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 57.25 | 11.42 | 252.55 | 129.67 |
| KF, high q | 2.39 | 2.25 | 3.35 | 2.33 |
| KF, best q | 2.23 | 2.21 | 2.43 | 2.20 |
| IMM, 2 CV modes (proposal) | 2.90 | 2.35 | 6.39 | 2.89 |
| IMM, CV + CT (7 modes) | 6.27 | 6.27 | 8.08 | 4.85 |
| KF, best q (real) | 3.23 | 2.46 | 7.86 | 3.39 |
| IMM, CV + CT (7 modes, real) | 9.32 | 9.58 | 11.67 | 6.12 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, fine-tuned, seed 1 | IMM, CV + CT (7 modes, real) | +2 [+1, +4] | -0 [-2, +1] (n.s.) | +3 [-1, +6] (n.s.) | +12 [+9, +15] |
| Transformer, fine-tuned, seed 2 | IMM, CV + CT (7 modes, real) | +3 [+2, +4] | -0 [-2, +1] (n.s.) | +4 [+1, +8] | +15 [+12, +19] |
| Transformer, fine-tuned, seed 3 | IMM, CV + CT (7 modes, real) | +1 [-0, +2] (n.s.) | -1 [-3, -0] | +2 [-1, +5] (n.s.) | +11 [+8, +14] |
| Transformer, fine-tuned, seed 1 | GRU, fine-tuned, seed 1 | -2 [-3, -0] | -1 [-3, +0] (n.s.) | -4 [-7, -0] | -1 [-4, +2] (n.s.) |
| Transformer, fine-tuned, seed 2 | GRU, fine-tuned, seed 2 | -3 [-5, -2] | -5 [-6, -3] | -2 [-6, +1] (n.s.) | +2 [-2, +5] (n.s.) |
| Transformer, fine-tuned, seed 3 | GRU, fine-tuned, seed 3 | -0 [-2, +1] (n.s.) | +0 [-2, +2] (n.s.) | -4 [-7, -1] | +1 [-2, +4] (n.s.) |
| GRU, fine-tuned, seed 1 | IMM, CV + CT (7 modes, real) | +4 [+2, +5] | +1 [-1, +3] (n.s.) | +6 [+2, +10] | +13 [+10, +16] |
| GRU, fine-tuned, seed 2 | IMM, CV + CT (7 modes, real) | +6 [+4, +8] | +4 [+2, +6] | +7 [+3, +11] | +14 [+10, +18] |
| GRU, fine-tuned, seed 3 | IMM, CV + CT (7 modes, real) | +1 [-0, +3] (n.s.) | -2 [-4, +0] (n.s.) | +6 [+3, +10] | +10 [+6, +13] |
| Transformer, fine-tuned, seed 1 | Transformer, seed 1 | -37 [-40, -34] | -39 [-43, -35] | -33 [-38, -29] | -32 [-37, -27] |
| Transformer, fine-tuned, seed 2 | Transformer, seed 2 | -37 [-40, -33] | -39 [-44, -35] | -31 [-35, -26] | -32 [-37, -27] |
| Transformer, fine-tuned, seed 3 | Transformer, seed 3 | -34 [-37, -31] | -35 [-39, -31] | -30 [-35, -26] | -32 [-37, -26] |
| GRU, fine-tuned, seed 1 | GRU, seed 1 | -102 [-112, -92] | -107 [-119, -95] | -83 [-94, -73] | -98 [-113, -82] |
| GRU, fine-tuned, seed 2 | GRU, seed 2 | -95 [-105, -86] | -99 [-111, -87] | -84 [-94, -73] | -91 [-109, -74] |
| GRU, fine-tuned, seed 3 | GRU, seed 3 | -106 [-115, -96] | -109 [-120, -98] | -92 [-103, -81] | -104 [-118, -90] |
| Transformer, seed 1 | IMM, CV + CT (7 modes) | +38 [+34, +41] | +41 [+37, +45] | +31 [+25, +38] | +29 [+23, +36] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | +38 [+34, +42] | +41 [+36, +46] | +30 [+24, +37] | +33 [+26, +40] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | +33 [+30, +37] | +36 [+32, +40] | +27 [+21, +33] | +27 [+21, +34] |
| Transformer, seed 1 | GRU, seed 1 | -67 [-74, -59] | -69 [-78, -61] | -54 [-62, -45] | -67 [-80, -54] |
| Transformer, seed 2 | GRU, seed 2 | -62 [-69, -55] | -65 [-72, -57] | -55 [-63, -47] | -58 [-72, -44] |
| Transformer, seed 3 | GRU, seed 3 | -72 [-79, -66] | -74 [-82, -66] | -66 [-75, -57] | -71 [-82, -61] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | +104 [+94, +114] | +111 [+99, +122] | +85 [+73, +96] | +96 [+80, +113] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | +100 [+90, +109] | +106 [+94, +117] | +85 [+74, +97] | +91 [+73, +109] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | +106 [+96, +115] | +110 [+99, +121] | +93 [+81, +105] | +99 [+85, +113] |
| Transformer, seed 1 | KF, best q | -14 [-19, -9] | -24 [-30, -18] | +9 [+0, +19] | +11 [+3, +19] |
| Transformer, seed 2 | KF, best q | -14 [-19, -9] | -24 [-31, -17] | +8 [-1, +18] (n.s.) | +15 [+6, +23] |
| Transformer, seed 3 | KF, best q | -19 [-24, -14] | -29 [-35, -23] | +5 [-3, +14] (n.s.) | +9 [+2, +17] |
| GRU, seed 1 | KF, best q | +52 [+41, +63] | +45 [+32, +59] | +63 [+50, +76] | +78 [+61, +94] |
| GRU, seed 2 | KF, best q | +48 [+37, +59] | +40 [+27, +54] | +64 [+50, +77] | +72 [+54, +90] |
| GRU, seed 3 | KF, best q | +54 [+43, +64] | +45 [+32, +57] | +71 [+58, +85] | +81 [+66, +95] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Fine-tuned transformer vs IMM (7 modes, real) | 3 | indistinguishable (+2.1 m, +1.3 %) | indistinguishable (-0.7 m, -0.4 %) | indistinguishable (+3.0 m, +1.5 %) | worse (+12.7 m, +6.9 %) |
| Fine-tuned transformer vs fine-tuned GRU | 3 | indistinguishable (-1.7 m, -1.0 %) | indistinguishable (-1.9 m, -1.2 %) | indistinguishable (-3.4 m, -1.7 %) | indistinguishable (+0.5 m, +0.2 %) |
| Fine-tuned GRU vs IMM (7 modes, real) | 3 | indistinguishable (+3.8 m, +2.3 %) | indistinguishable (+1.2 m, +0.8 %) | worse (+6.4 m, +3.3 %) | worse (+12.2 m, +6.7 %) |
| Fine-tuned transformer vs transformer | 3 | better (-35.7 m, -17.7 %) | better (-37.8 m, -19.8 %) | better (-31.4 m, -13.7 %) | better (-31.9 m, -14.0 %) |
| Fine-tuned GRU vs GRU | 3 | better (-101.1 m, -37.7 %) | better (-105.2 m, -40.5 %) | better (-86.2 m, -30.0 %) | better (-97.6 m, -33.3 %) |
| Transformer vs IMM (7 modes) | 3 | worse (+36.2 m, +21.9 %) | worse (+39.4 m, +26.1 %) | worse (+29.5 m, +14.8 %) | worse (+29.9 m, +15.1 %) |
| Transformer vs GRU | 3 | better (-67.1 m, -25.0 %) | better (-69.4 m, -26.7 %) | better (-58.3 m, -20.3 %) | better (-65.3 m, -22.3 %) |
| GRU vs IMM (7 modes) | 3 | worse (+103.3 m, +62.6 %) | worse (+108.8 m, +72.0 %) | worse (+87.8 m, +44.0 %) | worse (+95.1 m, +48.0 %) |
| Transformer vs KF, best q | 3 | better (-15.7 m, -7.2 %) | better (-25.9 m, -11.9 %) | indistinguishable (+7.6 m, +3.4 %) | worse (+11.6 m, +5.4 %) |
| GRU vs KF, best q | 3 | worse (+51.4 m, +23.7 %) | worse (+43.5 m, +20.1 %) | worse (+65.8 m, +29.7 %) | worse (+76.9 m, +35.5 %) |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 |
|---|---|---|---|
| steps | 2102 | 410 | 1 |
| KF, low q | 557 [493, 624] | 910 [755, 1033] | 268 [nan, nan] |
| KF, high q | 211 [203, 219] | 215 [201, 228] | 160 [nan, nan] |
| KF, best q | 221 [215, 228] | 219 [207, 231] | 141 [nan, nan] |
| IMM, 2 CV modes (proposal) | 220 [211, 228] | 218 [203, 231] | 156 [nan, nan] |
| IMM, CV + CT (7 modes) | 207 [199, 215] | 187 [174, 202] | 195 [nan, nan] |
| GRU, seed 1 | 279 [265, 295] | 298 [266, 332] | 679 [nan, nan] |
| GRU, seed 2 | 281 [265, 297] | 307 [272, 342] | 539 [nan, nan] |
| GRU, seed 3 | 291 [274, 307] | 313 [283, 343] | 486 [nan, nan] |
| Transformer, seed 1 | 233 [221, 247] | 243 [220, 269] | 433 [nan, nan] |
| Transformer, seed 2 | 233 [220, 245] | 241 [216, 267] | 481 [nan, nan] |
| Transformer, seed 3 | 231 [219, 243] | 231 [206, 258] | 475 [nan, nan] |
| KF, best q (real) | 236 [225, 247] | 271 [244, 293] | 158 [nan, nan] |
| IMM, CV + CT (7 modes, real) | 202 [193, 211] | 186 [172, 201] | 213 [nan, nan] |
| GRU, fine-tuned, seed 1 | 205 [197, 213] | 207 [190, 227] | 242 [nan, nan] |
| GRU, fine-tuned, seed 2 | 207 [199, 214] | 212 [194, 230] | 307 [nan, nan] |
| GRU, fine-tuned, seed 3 | 207 [199, 215] | 211 [192, 233] | 228 [nan, nan] |
| Transformer, fine-tuned, seed 1 | 202 [194, 211] | 202 [183, 221] | 317 [nan, nan] |
| Transformer, fine-tuned, seed 2 | 205 [196, 214] | 207 [187, 227] | 325 [nan, nan] |
| Transformer, fine-tuned, seed 3 | 203 [194, 211] | 197 [179, 218] | 314 [nan, nan] |

## real_test_slow

195 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 596 [559, 632] | 254 [242, 266] | 938 [884, 991] | 843 [792, 893] | 38 |
| KF, high q | 197 [195, 199] | 190 [188, 193] | 215 [210, 220] | 196 [192, 201] | 26 |
| KF, best q | 219 [217, 220] | 218 [215, 220] | 220 [216, 224] | 220 [216, 224] | 52 |
| IMM, 2 CV modes (proposal) | 177 [174, 179] | 156 [153, 159] | 216 [211, 221] | 190 [185, 196] | 188 |
| IMM, CV + CT (7 modes) | 191 [187, 194] | 176 [171, 182] | 213 [207, 219] | 208 [202, 215] | 815 |
| GRU, seed 1 | 438 [418, 460] | 405 [388, 423] | 481 [444, 522] | 487 [451, 527] | 432 |
| GRU, seed 2 | 422 [406, 438] | 395 [378, 414] | 468 [446, 489] | 451 [428, 472] | 361 |
| GRU, seed 3 | 411 [398, 423] | 387 [372, 402] | 446 [426, 464] | 444 [422, 466] | 313 |
| Transformer, seed 1 | 292 [285, 299] | 275 [266, 284] | 325 [314, 336] | 308 [297, 319] | 789 |
| Transformer, seed 2 | 280 [273, 286] | 258 [250, 267] | 316 [305, 327] | 301 [290, 313] | 741 |
| Transformer, seed 3 | 286 [279, 292] | 261 [253, 270] | 332 [320, 344] | 306 [294, 318] | 866 |
| KF, best q (real) | 197 [193, 201] | 166 [164, 169] | 267 [258, 276] | 197 [191, 203] | 70 |
| IMM, CV + CT (7 modes, real) | 194 [190, 198] | 180 [175, 186] | 221 [215, 228] | 205 [198, 212] | 831 |
| GRU, fine-tuned, seed 1 | 239 [229, 251] | 218 [210, 226] | 266 [247, 286] | 271 [248, 300] | 348 |
| GRU, fine-tuned, seed 2 | 257 [248, 267] | 239 [229, 250] | 284 [271, 296] | 282 [268, 297] | 407 |
| GRU, fine-tuned, seed 3 | 220 [214, 228] | 200 [194, 207] | 250 [237, 264] | 246 [233, 261] | 364 |
| Transformer, fine-tuned, seed 1 | 238 [232, 245] | 219 [210, 227] | 273 [262, 283] | 258 [248, 268] | 822 |
| Transformer, fine-tuned, seed 2 | 228 [223, 234] | 205 [198, 211] | 268 [259, 278] | 252 [243, 261] | 842 |
| Transformer, fine-tuned, seed 3 | 224 [219, 229] | 201 [195, 207] | 264 [254, 273] | 245 [236, 254] | 816 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 423.6 [410.9, 438.0] | 395.8 [386.8, 405.1] | 464.9 [446.1, 481.0] | 460.8 [444.4, 487.5] |
| Transformer (3 seeds) | 3 | 285.9 [279.6, 292.2] | 264.6 [258.5, 274.6] | 324.4 [315.9, 332.2] | 305.3 [301.3, 308.3] |
| GRU, fine-tuned (3 seeds) | 3 | 239.0 [220.5, 257.4] | 219.1 [200.4, 239.2] | 266.6 [249.8, 284.0] | 266.5 [246.4, 282.1] |
| Transformer, fine-tuned (3 seeds) | 3 | 230.3 [224.0, 238.4] | 208.1 [201.1, 218.5] | 268.3 [263.5, 272.9] | 251.7 [245.1, 257.9] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 150.19 | 15.71 | 512.04 | 179.64 |
| KF, high q | 2.55 | 2.20 | 3.69 | 2.37 |
| KF, best q | 2.26 | 2.20 | 2.43 | 2.26 |
| IMM, 2 CV modes (proposal) | 2.95 | 2.27 | 5.15 | 2.70 |
| IMM, CV + CT (7 modes) | 7.19 | 7.45 | 7.24 | 6.31 |
| KF, best q (real) | 4.22 | 2.33 | 10.44 | 3.33 |
| IMM, CV + CT (7 modes, real) | 10.14 | 10.54 | 10.61 | 8.33 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer, fine-tuned, seed 1 | IMM, CV + CT (7 modes, real) | +44 [+38, +51] | +38 [+30, +47] | +51 [+43, +61] | +53 [+45, +62] |
| Transformer, fine-tuned, seed 2 | IMM, CV + CT (7 modes, real) | +34 [+31, +37] | +24 [+21, +28] | +47 [+41, +53] | +47 [+41, +53] |
| Transformer, fine-tuned, seed 3 | IMM, CV + CT (7 modes, real) | +30 [+26, +33] | +21 [+17, +25] | +42 [+35, +49] | +40 [+33, +48] |
| Transformer, fine-tuned, seed 1 | GRU, fine-tuned, seed 1 | -1 [-10, +6] (n.s.) | +1 [-5, +6] (n.s.) | +7 [-9, +20] (n.s.) | -13 [-37, +5] (n.s.) |
| Transformer, fine-tuned, seed 2 | GRU, fine-tuned, seed 2 | -29 [-36, -22] | -35 [-44, -26] | -16 [-27, -6] | -30 [-43, -19] |
| Transformer, fine-tuned, seed 3 | GRU, fine-tuned, seed 3 | +3 [-2, +8] (n.s.) | +1 [-4, +6] (n.s.) | +14 [+2, +24] | -1 [-11, +8] (n.s.) |
| GRU, fine-tuned, seed 1 | IMM, CV + CT (7 modes, real) | +45 [+35, +57] | +37 [+29, +45] | +45 [+26, +66] | +66 [+43, +97] |
| GRU, fine-tuned, seed 2 | IMM, CV + CT (7 modes, real) | +63 [+55, +71] | +59 [+50, +68] | +63 [+51, +74] | +77 [+64, +92] |
| GRU, fine-tuned, seed 3 | IMM, CV + CT (7 modes, real) | +26 [+19, +34] | +20 [+13, +26] | +28 [+15, +44] | +42 [+29, +56] |
| Transformer, fine-tuned, seed 1 | Transformer, seed 1 | -54 [-57, -51] | -56 [-61, -52] | -52 [-57, -47] | -50 [-55, -46] |
| Transformer, fine-tuned, seed 2 | Transformer, seed 2 | -51 [-54, -48] | -54 [-58, -50] | -47 [-52, -43] | -49 [-53, -45] |
| Transformer, fine-tuned, seed 3 | Transformer, seed 3 | -62 [-65, -59] | -60 [-64, -56] | -69 [-74, -63] | -61 [-66, -56] |
| GRU, fine-tuned, seed 1 | GRU, seed 1 | -199 [-214, -185] | -187 [-203, -173] | -215 [-241, -191] | -216 [-244, -191] |
| GRU, fine-tuned, seed 2 | GRU, seed 2 | -165 [-175, -154] | -156 [-169, -144] | -184 [-197, -169] | -169 [-185, -151] |
| GRU, fine-tuned, seed 3 | GRU, seed 3 | -190 [-202, -178] | -186 [-200, -173] | -196 [-213, -179] | -198 [-219, -177] |
| Transformer, seed 1 | IMM, CV + CT (7 modes) | +102 [+96, +107] | +98 [+90, +106] | +112 [+102, +121] | +100 [+90, +110] |
| Transformer, seed 2 | IMM, CV + CT (7 modes) | +89 [+84, +93] | +82 [+77, +88] | +103 [+94, +112] | +93 [+85, +101] |
| Transformer, seed 3 | IMM, CV + CT (7 modes) | +95 [+91, +100] | +85 [+79, +91] | +119 [+109, +128] | +98 [+88, +107] |
| Transformer, seed 1 | GRU, seed 1 | -146 [-164, -130] | -130 [-145, -117] | -156 [-195, -123] | -179 [-213, -149] |
| Transformer, seed 2 | GRU, seed 2 | -142 [-153, -132] | -137 [-150, -125] | -152 [-166, -136] | -149 [-165, -133] |
| Transformer, seed 3 | GRU, seed 3 | -125 [-133, -117] | -126 [-136, -116] | -114 [-126, -101] | -138 [-155, -122] |
| GRU, seed 1 | IMM, CV + CT (7 modes) | +247 [+229, +268] | +229 [+215, +245] | +268 [+230, +310] | +279 [+242, +318] |
| GRU, seed 2 | IMM, CV + CT (7 modes) | +231 [+219, +246] | +219 [+205, +235] | +254 [+234, +274] | +242 [+223, +262] |
| GRU, seed 3 | IMM, CV + CT (7 modes) | +220 [+210, +231] | +211 [+199, +223] | +233 [+214, +250] | +236 [+215, +256] |
| Transformer, seed 1 | KF, best q | +74 [+67, +80] | +57 [+48, +66] | +105 [+94, +116] | +88 [+77, +99] |
| Transformer, seed 2 | KF, best q | +61 [+54, +68] | +41 [+32, +50] | +96 [+85, +108] | +81 [+70, +92] |
| Transformer, seed 3 | KF, best q | +67 [+61, +74] | +43 [+35, +52] | +112 [+101, +124] | +86 [+74, +98] |
| GRU, seed 1 | KF, best q | +219 [+199, +241] | +187 [+170, +206] | +261 [+224, +302] | +267 [+230, +307] |
| GRU, seed 2 | KF, best q | +203 [+188, +220] | +178 [+161, +197] | +248 [+226, +269] | +231 [+208, +253] |
| GRU, seed 3 | KF, best q | +192 [+179, +205] | +169 [+155, +185] | +226 [+207, +244] | +224 [+202, +246] |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Fine-tuned transformer vs IMM (7 modes, real) | 3 | worse (+36.1 m, +18.6 %) | worse (+27.8 m, +15.4 %) | worse (+46.8 m, +21.1 %) | worse (+47.0 m, +22.9 %) |
| Fine-tuned transformer vs fine-tuned GRU | 3 | indistinguishable (-8.7 m, -3.6 %) | indistinguishable (-11.0 m, -5.0 %) | indistinguishable (+1.6 m, +0.6 %) | indistinguishable (-14.8 m, -5.6 %) |
| Fine-tuned GRU vs IMM (7 modes, real) | 3 | worse (+44.8 m, +23.1 %) | worse (+38.8 m, +21.5 %) | worse (+45.1 m, +20.4 %) | worse (+61.8 m, +30.2 %) |
| Fine-tuned transformer vs transformer | 3 | better (-55.6 m, -19.4 %) | better (-56.6 m, -21.4 %) | better (-56.1 m, -17.3 %) | better (-53.5 m, -17.5 %) |
| Fine-tuned GRU vs GRU | 3 | better (-184.6 m, -43.6 %) | better (-176.7 m, -44.6 %) | better (-198.3 m, -42.6 %) | better (-194.3 m, -42.2 %) |
| Transformer vs IMM (7 modes) | 3 | worse (+95.3 m, +50.0 %) | worse (+88.5 m, +50.2 %) | worse (+111.2 m, +52.2 %) | worse (+97.1 m, +46.6 %) |
| Transformer vs GRU | 3 | better (-137.7 m, -32.5 %) | better (-131.1 m, -33.1 %) | better (-140.5 m, -30.2 %) | better (-155.5 m, -33.8 %) |
| GRU vs IMM (7 modes) | 3 | worse (+233.0 m, +122.2 %) | worse (+219.6 m, +124.6 %) | worse (+251.8 m, +118.1 %) | worse (+252.7 m, +121.4 %) |
| Transformer vs KF, best q | 3 | worse (+67.4 m, +30.8 %) | worse (+47.0 m, +21.6 %) | worse (+104.6 m, +47.6 %) | worse (+85.3 m, +38.8 %) |
| GRU vs KF, best q | 3 | worse (+205.1 m, +93.9 %) | worse (+178.1 m, +81.9 %) | worse (+245.2 m, +111.6 %) | worse (+240.8 m, +109.5 %) |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 |
|---|---|---|---|
| steps | 3056 | 1157 | 46 |
| KF, low q | 1021 [956, 1080] | 935 [869, 998] | 528 [291, 801] |
| KF, high q | 220 [214, 226] | 224 [215, 233] | 246 [196, 297] |
| KF, best q | 221 [216, 227] | 219 [211, 227] | 254 [219, 298] |
| IMM, 2 CV modes (proposal) | 222 [216, 228] | 232 [223, 240] | 248 [196, 301] |
| IMM, CV + CT (7 modes) | 212 [206, 218] | 219 [208, 228] | 224 [179, 268] |
| GRU, seed 1 | 500 [468, 533] | 427 [393, 466] | 544 [288, 711] |
| GRU, seed 2 | 500 [473, 523] | 435 [405, 463] | 322 [260, 375] |
| GRU, seed 3 | 471 [447, 492] | 413 [385, 439] | 418 [275, 548] |
| Transformer, seed 1 | 330 [316, 342] | 328 [310, 347] | 284 [247, 322] |
| Transformer, seed 2 | 323 [309, 336] | 321 [303, 338] | 266 [228, 306] |
| Transformer, seed 3 | 337 [323, 350] | 342 [322, 364] | 294 [254, 326] |
| KF, best q (real) | 281 [271, 291] | 293 [280, 306] | 271 [194, 352] |
| IMM, CV + CT (7 modes, real) | 222 [214, 229] | 230 [219, 240] | 229 [170, 282] |
| GRU, fine-tuned, seed 1 | 268 [252, 283] | 259 [243, 277] | 358 [243, 441] |
| GRU, fine-tuned, seed 2 | 300 [283, 317] | 270 [255, 284] | 313 [257, 355] |
| GRU, fine-tuned, seed 3 | 255 [242, 268] | 245 [232, 257] | 351 [253, 417] |
| Transformer, fine-tuned, seed 1 | 273 [261, 285] | 285 [270, 301] | 297 [234, 348] |
| Transformer, fine-tuned, seed 2 | 273 [261, 284] | 279 [264, 293] | 275 [228, 315] |
| Transformer, fine-tuned, seed 3 | 265 [254, 276] | 275 [259, 290] | 279 [230, 311] |
