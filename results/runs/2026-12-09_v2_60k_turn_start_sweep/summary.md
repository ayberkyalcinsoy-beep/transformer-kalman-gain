# Run 2026-12-09_v2_60k_turn_start_sweep

- Config: Phase 5: the Test-E turn started after 40–140 s of straight flight, the GRU and the transformer trained on 60k tracks of v2
- Git commit: 211a7e021bfb0ffc3f2942da665f31456a15ba1f
- Created: 2026-12-09T05:28:42+00:00

The fixed scenario 'test_e' (110 m/s, a turn of 60 s at 3 °/s, 270 s in all) with its turn starting at 40, 60, 80, 100, 120, 140 s. 300 runs of 135 steps per start time, seed 4242, T = 2 s; every run has its own noise streams, so a run has the same noise at every start time. Windows before, in and after the turn, burn-in 20 s. Position RMSE in metres with the 95 % bootstrap interval.

![The scores by the start of the turn](figures/turn_sweep.png)

RMSE in the turn (m), by the start of the turn:

| Method | 40 s | 60 s | 80 s | 100 s | 120 s | 140 s |
|---|---|---|---|---|---|---|
| KF, best q | 230 [226, 234] | 232 [228, 235] | 233 [230, 237] | 233 [229, 237] | 233 [229, 236] | 232 [228, 236] |
| IMM, CV + CT (7 modes) | 199 [195, 203] | 201 [198, 205] | 201 [198, 205] | 203 [199, 207] | 201 [197, 205] | 203 [199, 208] |
| GRU, seed 1 | 184 [180, 189] | 181 [177, 185] | 179 [175, 183] | 180 [176, 184] | 179 [174, 183] | 180 [176, 184] |
| GRU, seed 2 | 185 [181, 189] | 181 [177, 185] | 178 [175, 182] | 180 [176, 184] | 179 [174, 183] | 180 [175, 184] |
| GRU, seed 3 | 184 [180, 189] | 180 [177, 184] | 180 [176, 184] | 181 [177, 185] | 179 [175, 184] | 181 [177, 186] |
| Transformer, seed 1 | 186 [181, 191] | 182 [178, 186] | 180 [177, 184] | 182 [178, 186] | 181 [176, 185] | 182 [178, 186] |
| Transformer, seed 2 | 186 [182, 191] | 181 [178, 186] | 181 [177, 185] | 181 [177, 185] | 180 [176, 184] | 181 [177, 185] |
| Transformer, seed 3 | 185 [181, 190] | 181 [177, 185] | 180 [176, 184] | 182 [178, 186] | 180 [176, 184] | 181 [177, 186] |

Peak error (m), by the start of the turn:

| Method | 40 s | 60 s | 80 s | 100 s | 120 s | 140 s |
|---|---|---|---|---|---|---|
| KF, best q | 254 [245, 271] | 244 [243, 260] | 245 [244, 261] | 243 [242, 260] | 249 [244, 263] | 251 [245, 267] |
| IMM, CV + CT (7 modes) | 260 [247, 277] | 287 [275, 300] | 293 [280, 305] | 307 [294, 321] | 301 [290, 318] | 299 [288, 314] |
| GRU, seed 1 | 241 [231, 257] | 270 [256, 283] | 265 [254, 279] | 277 [263, 291] | 277 [262, 292] | 270 [256, 285] |
| GRU, seed 2 | 247 [235, 261] | 273 [259, 287] | 270 [258, 283] | 279 [265, 293] | 280 [265, 294] | 275 [261, 290] |
| GRU, seed 3 | 245 [234, 260] | 272 [258, 286] | 269 [257, 282] | 280 [266, 294] | 281 [266, 296] | 276 [261, 290] |
| Transformer, seed 1 | 241 [231, 256] | 266 [252, 280] | 270 [259, 284] | 283 [269, 297] | 284 [269, 298] | 279 [264, 294] |
| Transformer, seed 2 | 248 [236, 262] | 271 [257, 285] | 270 [258, 283] | 280 [265, 294] | 281 [266, 296] | 277 [262, 291] |
| Transformer, seed 3 | 244 [234, 260] | 268 [254, 282] | 266 [255, 279] | 279 [264, 293] | 279 [264, 294] | 275 [260, 290] |

Spread: how much the worst RMSE in the turn exceeds the best one, over the start times.

| Method | Best (m) | at (s) | Worst (m) | at (s) | Spread | At most +5 % |
|---|---|---|---|---|---|---|
| KF, best q | 230.0 | 40 | 233.1 | 100 | +1.3 % |  |
| IMM, CV + CT (7 modes) | 199.1 | 40 | 203.3 | 140 | +2.1 % |  |
| GRU, seed 1 | 178.5 | 80 | 184.4 | 40 | +3.3 % | yes |
| GRU, seed 2 | 178.5 | 80 | 184.9 | 40 | +3.6 % | yes |
| GRU, seed 3 | 179.4 | 120 | 184.3 | 40 | +2.7 % | yes |
| Transformer, seed 1 | 180.4 | 80 | 185.9 | 40 | +3.0 % |  |
| Transformer, seed 2 | 179.9 | 120 | 186.4 | 40 | +3.6 % |  |
| Transformer, seed 3 | 179.9 | 120 | 185.4 | 40 | +3.1 % |  |

Criterion: the spread of GRU, seed 1, GRU, seed 2, GRU, seed 3 is at most +5 %: met.

# Every start time

## turn_at_40s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 220 [219, 222] | 220 [214, 226] | 230 [226, 234] | 217 [215, 219] | 44 | 254 [245, 271] | 28 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 161 [159, 163] | 188 [181, 194] | 199 [195, 203] | 142 [139, 144] | 559 | 260 [247, 277] | 18 | 2 [2, 2] |
| GRU, seed 1 | 146 [144, 148] | 182 [175, 189] | 184 [180, 189] | 124 [122, 127] | 381 | 241 [231, 257] | 14 | 2 [2, 2] |
| GRU, seed 2 | 146 [144, 149] | 182 [175, 188] | 185 [181, 189] | 124 [122, 127] | 324 | 247 [235, 261] | 14 | 2 [2, 2] |
| GRU, seed 3 | 146 [144, 148] | 181 [175, 188] | 184 [180, 189] | 124 [122, 127] | 274 | 245 [234, 260] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 147 [145, 150] | 183 [176, 189] | 186 [181, 191] | 125 [123, 128] | 812 | 241 [231, 256] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 148 [145, 150] | 182 [175, 188] | 186 [182, 191] | 126 [124, 129] | 858 | 248 [236, 262] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 147 [145, 149] | 184 [177, 190] | 185 [181, 190] | 125 [122, 127] | 765 | 244 [234, 260] | 14 | 2 [2, 2] |

Turn from 40 s to 100 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 330.1 m = 1.5 x 220.1 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 146.0 [145.9, 146.2] | 181.6 [181.2, 182.1] | 184.5 [184.3, 184.9] | 124.4 [124.3, 124.4] | 244.4 [241.4, 246.7] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 147.3 [146.8, 147.7] | 182.8 [181.6, 183.8] | 185.9 [185.4, 186.4] | 125.5 [124.9, 126.3] | 244.2 [240.7, 247.8] | 2 [2, 2] |

## turn_at_60s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 222] | 218 [214, 222] | 232 [228, 235] | 217 [215, 219] | 41 | 244 [243, 260] | 50 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 164 [162, 166] | 170 [165, 174] | 201 [198, 205] | 145 [142, 147] | 576 | 287 [275, 300] | 14 | 2 [2, 2] |
| GRU, seed 1 | 147 [144, 149] | 165 [159, 170] | 181 [177, 185] | 124 [122, 127] | 345 | 270 [256, 283] | 14 | 2 [2, 2] |
| GRU, seed 2 | 147 [145, 150] | 165 [160, 170] | 181 [177, 185] | 125 [122, 129] | 355 | 273 [259, 287] | 14 | 2 [2, 2] |
| GRU, seed 3 | 147 [145, 149] | 164 [159, 169] | 180 [177, 184] | 126 [123, 129] | 332 | 272 [258, 286] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 148 [146, 150] | 166 [160, 171] | 182 [178, 186] | 126 [123, 129] | 758 | 266 [252, 280] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 148 [146, 150] | 165 [160, 170] | 181 [178, 186] | 127 [124, 130] | 803 | 271 [257, 285] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 148 [146, 150] | 167 [162, 172] | 181 [177, 185] | 127 [124, 130] | 1007 | 268 [254, 282] | 14 | 2 [2, 2] |

Turn from 60 s to 120 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 326.6 m = 1.5 x 217.8 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 147.0 [146.5, 147.2] | 164.6 [164.3, 164.9] | 180.8 [180.5, 181.2] | 125.3 [124.5, 125.9] | 271.7 [269.9, 272.9] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 148.0 [147.9, 148.2] | 165.6 [164.7, 166.6] | 181.4 [181.1, 181.7] | 126.6 [126.3, 126.9] | 268.5 [266.5, 271.2] | 2 [2, 2] |

## turn_at_80s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 223] | 217 [213, 220] | 233 [230, 237] | 217 [215, 219] | 54 | 245 [244, 261] | 48 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 165 [163, 167] | 158 [153, 162] | 201 [198, 205] | 149 [146, 152] | 1268 | 293 [280, 305] | 14 | 2 [2, 2] |
| GRU, seed 1 | 147 [144, 149] | 153 [149, 157] | 179 [175, 183] | 126 [123, 129] | 389 | 265 [254, 279] | 14 | 2 [2, 2] |
| GRU, seed 2 | 147 [145, 150] | 154 [150, 159] | 178 [175, 182] | 127 [123, 130] | 430 | 270 [258, 283] | 14 | 2 [2, 2] |
| GRU, seed 3 | 148 [145, 150] | 153 [149, 158] | 180 [176, 184] | 127 [124, 131] | 470 | 269 [257, 282] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 149 [146, 151] | 154 [150, 158] | 180 [177, 184] | 129 [126, 132] | 962 | 270 [259, 284] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 149 [146, 151] | 154 [150, 158] | 181 [177, 185] | 128 [125, 132] | 994 | 270 [258, 283] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 149 [147, 151] | 155 [151, 159] | 180 [176, 184] | 129 [126, 132] | 1031 | 266 [255, 279] | 14 | 2 [2, 2] |

Turn from 80 s to 140 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 325.3 m = 1.5 x 216.9 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 147.2 [146.7, 147.6] | 153.5 [153.1, 154.1] | 178.9 [178.5, 179.8] | 126.6 [126.0, 127.1] | 268.0 [265.3, 270.0] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 148.8 [148.6, 149.0] | 154.4 [153.9, 155.3] | 180.4 [180.2, 180.5] | 128.6 [128.4, 128.8] | 268.7 [266.0, 270.2] | 2 [2, 2] |

## turn_at_100s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 223] | 216 [213, 219] | 233 [229, 237] | 217 [215, 220] | 76 | 243 [242, 260] | 28 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 166 [164, 168] | 149 [146, 153] | 203 [199, 207] | 155 [152, 158] | 1249 | 307 [294, 321] | 16 | 2 [2, 2] |
| GRU, seed 1 | 148 [146, 150] | 145 [141, 149] | 180 [176, 184] | 130 [126, 133] | 454 | 277 [263, 291] | 14 | 2 [2, 2] |
| GRU, seed 2 | 149 [146, 151] | 146 [142, 151] | 180 [176, 184] | 130 [127, 133] | 458 | 279 [265, 293] | 14 | 2 [2, 2] |
| GRU, seed 3 | 149 [146, 151] | 146 [141, 150] | 181 [177, 185] | 130 [127, 134] | 453 | 280 [266, 294] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 151 [148, 153] | 146 [142, 150] | 182 [178, 186] | 134 [130, 137] | 985 | 283 [269, 297] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 150 [147, 152] | 147 [143, 150] | 181 [177, 185] | 132 [129, 136] | 1106 | 280 [265, 294] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 151 [149, 153] | 148 [144, 151] | 182 [178, 186] | 134 [130, 137] | 1068 | 279 [264, 293] | 14 | 2 [2, 2] |

Turn from 100 s to 160 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 324.5 m = 1.5 x 216.3 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 148.4 [148.1, 148.7] | 145.7 [145.2, 146.4] | 180.4 [180.2, 180.7] | 129.9 [129.7, 130.1] | 278.8 [276.9, 280.2] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 150.5 [149.8, 151.0] | 146.7 [146.1, 147.5] | 181.6 [180.7, 182.1] | 133.4 [132.5, 133.9] | 280.7 [278.7, 283.4] | 2 [2, 2] |

## turn_at_120s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 222] | 217 [214, 219] | 233 [229, 236] | 217 [214, 219] | 78 | 249 [244, 263] | 60 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 166 [164, 167] | 144 [140, 147] | 201 [197, 205] | 162 [159, 165] | 1286 | 301 [290, 318] | 14 | 2 [2, 2] |
| GRU, seed 1 | 148 [146, 150] | 139 [136, 143] | 179 [174, 183] | 134 [130, 138] | 466 | 277 [262, 292] | 14 | 2 [2, 2] |
| GRU, seed 2 | 148 [146, 151] | 141 [137, 145] | 179 [174, 183] | 134 [130, 138] | 477 | 280 [265, 294] | 14 | 2 [2, 2] |
| GRU, seed 3 | 148 [146, 151] | 140 [136, 144] | 179 [175, 184] | 134 [131, 138] | 437 | 281 [266, 296] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 150 [148, 152] | 140 [137, 144] | 181 [176, 185] | 137 [134, 141] | 1212 | 284 [269, 298] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 150 [147, 152] | 141 [137, 145] | 180 [176, 184] | 136 [132, 140] | 1252 | 281 [266, 296] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 151 [149, 153] | 142 [138, 146] | 180 [176, 184] | 139 [135, 142] | 1258 | 279 [264, 294] | 14 | 2 [2, 2] |

Turn from 120 s to 180 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 324.8 m = 1.5 x 216.5 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 148.2 [148.0, 148.4] | 139.9 [139.4, 140.6] | 178.9 [178.5, 179.4] | 134.0 [133.7, 134.4] | 279.1 [276.8, 280.9] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 150.1 [149.6, 150.9] | 141.1 [140.4, 141.9] | 180.1 [179.9, 180.5] | 137.4 [136.0, 138.9] | 281.1 [278.7, 283.6] | 2 [2, 2] |

## turn_at_140s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 222] | 217 [214, 219] | 232 [228, 236] | 218 [214, 221] | 88 | 251 [245, 267] | 40 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 165 [163, 167] | 139 [136, 142] | 203 [199, 208] | 169 [166, 173] | 1495 | 299 [288, 314] | 14 | 2 [2, 2] |
| GRU, seed 1 | 148 [146, 151] | 135 [131, 138] | 180 [176, 184] | 140 [136, 145] | 427 | 270 [256, 285] | 14 | 2 [2, 2] |
| GRU, seed 2 | 149 [147, 151] | 136 [132, 139] | 180 [175, 184] | 140 [136, 145] | 427 | 275 [261, 290] | 14 | 2 [2, 2] |
| GRU, seed 3 | 149 [146, 151] | 135 [131, 138] | 181 [177, 186] | 140 [136, 144] | 421 | 276 [261, 290] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 150 [148, 152] | 136 [132, 139] | 182 [178, 186] | 143 [139, 147] | 920 | 279 [264, 294] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 150 [148, 152] | 136 [133, 140] | 181 [177, 185] | 143 [139, 147] | 943 | 277 [262, 291] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 151 [149, 153] | 137 [134, 141] | 181 [177, 186] | 145 [141, 149] | 977 | 275 [260, 290] | 14 | 2 [2, 2] |

Turn from 140 s to 200 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 324.8 m = 1.5 x 216.5 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 148.6 [148.3, 148.8] | 135.1 [134.6, 135.8] | 180.4 [179.9, 181.1] | 140.3 [140.2, 140.4] | 273.8 [270.4, 275.8] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 150.4 [150.0, 151.1] | 136.3 [135.7, 137.2] | 181.5 [181.0, 182.0] | 143.8 [143.3, 144.9] | 277.1 [275.1, 279.3] | 2 [2, 2] |
