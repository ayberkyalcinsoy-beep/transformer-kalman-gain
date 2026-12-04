# Run 2026-12-04_gru_v2_turn_start_sweep

- Config: Phase 4: the Test-E turn started after 40–140 s of straight flight, the GRU trained on data v2
- Git commit: ce99333c7e5bba03691f322dead6f87c785e36c5
- Created: 2026-12-04T16:52:53+00:00

The fixed scenario 'test_e' (110 m/s, a turn of 60 s at 3 °/s, 270 s in all) with its turn starting at 40, 60, 80, 100, 120, 140 s. 300 runs of 135 steps per start time, seed 4242, T = 2 s; every run has its own noise streams, so a run has the same noise at every start time. Windows before, in and after the turn, burn-in 20 s. Position RMSE in metres with the 95 % bootstrap interval.

![The scores by the start of the turn](figures/turn_sweep.png)

RMSE in the turn (m), by the start of the turn:

| Method | 40 s | 60 s | 80 s | 100 s | 120 s | 140 s |
|---|---|---|---|---|---|---|
| KF, best q | 230 [226, 234] | 232 [228, 235] | 233 [230, 237] | 233 [229, 237] | 233 [229, 236] | 232 [228, 236] |
| IMM, CV + CT (7 modes) | 199 [195, 203] | 201 [198, 205] | 201 [198, 205] | 203 [199, 207] | 201 [197, 205] | 203 [199, 208] |
| GRU, seed 1 | 185 [180, 189] | 182 [178, 185] | 180 [176, 184] | 182 [178, 186] | 180 [175, 184] | 182 [177, 186] |
| GRU, seed 2 | 186 [182, 191] | 184 [180, 188] | 182 [178, 186] | 183 [179, 187] | 182 [177, 186] | 182 [178, 187] |
| GRU, seed 3 | 183 [178, 187] | 181 [177, 185] | 180 [176, 184] | 182 [178, 186] | 181 [177, 186] | 183 [178, 187] |
| GRU v1, seed 1 | 180 [176, 184] | 184 [180, 188] | 210 [206, 215] | 252 [245, 259] | 276 [269, 284] | 293 [286, 301] |
| GRU v1, seed 2 | 179 [175, 183] | 182 [178, 186] | 236 [230, 242] | 282 [276, 289] | 301 [294, 308] | 316 [309, 323] |
| GRU v1, seed 3 | 179 [175, 183] | 181 [177, 185] | 218 [214, 223] | 243 [237, 249] | 256 [250, 262] | 271 [264, 277] |

Peak error (m), by the start of the turn:

| Method | 40 s | 60 s | 80 s | 100 s | 120 s | 140 s |
|---|---|---|---|---|---|---|
| KF, best q | 254 [245, 271] | 244 [243, 260] | 245 [244, 261] | 243 [242, 260] | 249 [244, 263] | 251 [245, 267] |
| IMM, CV + CT (7 modes) | 260 [247, 277] | 287 [275, 300] | 293 [280, 305] | 307 [294, 321] | 301 [290, 318] | 299 [288, 314] |
| GRU, seed 1 | 237 [227, 254] | 269 [255, 283] | 269 [256, 282] | 284 [270, 297] | 281 [267, 296] | 278 [263, 292] |
| GRU, seed 2 | 251 [240, 266] | 279 [265, 292] | 278 [265, 291] | 291 [276, 304] | 290 [275, 305] | 281 [266, 296] |
| GRU, seed 3 | 241 [230, 256] | 270 [256, 284] | 271 [259, 284] | 283 [269, 297] | 284 [269, 298] | 281 [265, 295] |
| GRU v1, seed 1 | 214 [208, 226] | 212 [206, 226] | 306 [290, 323] | 463 [443, 484] | 531 [512, 551] | 578 [559, 596] |
| GRU v1, seed 2 | 215 [209, 228] | 216 [206, 228] | 394 [376, 413] | 539 [520, 557] | 589 [571, 606] | 636 [620, 652] |
| GRU v1, seed 3 | 215 [208, 227] | 208 [202, 222] | 355 [341, 373] | 474 [452, 493] | 515 [495, 534] | 560 [542, 578] |

Spread: how much the worst RMSE in the turn exceeds the best one, over the start times.

| Method | Best (m) | at (s) | Worst (m) | at (s) | Spread | At most +5 % |
|---|---|---|---|---|---|---|
| KF, best q | 230.0 | 40 | 233.1 | 100 | +1.3 % |  |
| IMM, CV + CT (7 modes) | 199.1 | 40 | 203.3 | 140 | +2.1 % |  |
| GRU, seed 1 | 179.8 | 120 | 184.5 | 40 | +2.6 % | yes |
| GRU, seed 2 | 181.5 | 120 | 186.3 | 40 | +2.6 % | yes |
| GRU, seed 3 | 180.1 | 80 | 182.9 | 40 | +1.5 % | yes |
| GRU v1, seed 1 | 180.3 | 40 | 293.2 | 140 | +62.6 % |  |
| GRU v1, seed 2 | 178.9 | 40 | 315.9 | 140 | +76.5 % |  |
| GRU v1, seed 3 | 178.9 | 40 | 270.6 | 140 | +51.3 % |  |

Criterion: the spread of GRU, seed 1, GRU, seed 2, GRU, seed 3 is at most +5 %: met.

# Every start time

## turn_at_40s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 220 [219, 222] | 220 [214, 226] | 230 [226, 234] | 217 [215, 219] | 31 | 254 [245, 271] | 28 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 161 [159, 163] | 188 [181, 194] | 199 [195, 203] | 142 [139, 144] | 469 | 260 [247, 277] | 18 | 2 [2, 2] |
| GRU, seed 1 | 148 [145, 150] | 185 [179, 192] | 185 [180, 189] | 127 [124, 130] | 176 | 237 [227, 254] | 14 | 2 [2, 2] |
| GRU, seed 2 | 148 [146, 150] | 184 [177, 190] | 186 [182, 191] | 127 [124, 129] | 177 | 251 [240, 266] | 14 | 2 [2, 2] |
| GRU, seed 3 | 146 [144, 148] | 184 [177, 190] | 183 [178, 187] | 125 [122, 127] | 179 | 241 [230, 256] | 14 | 2 [2, 2] |
| GRU v1, seed 1 | 159 [157, 161] | 173 [167, 180] | 180 [176, 184] | 149 [146, 152] | 180 | 214 [208, 226] | 12 | 2 [2, 2] |
| GRU v1, seed 2 | 160 [158, 162] | 177 [170, 184] | 179 [175, 183] | 151 [148, 153] | 173 | 215 [209, 228] | 12 | 2 [2, 2] |
| GRU v1, seed 3 | 162 [159, 164] | 175 [169, 182] | 179 [175, 183] | 153 [151, 156] | 179 | 215 [208, 227] | 12 | 2 [2, 2] |

Turn from 40 s to 100 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 330.1 m = 1.5 x 220.1 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 147.3 [146.0, 148.0] | 184.2 [183.5, 185.3] | 184.6 [182.9, 186.3] | 126.0 [124.8, 126.7] | 243.2 [237.0, 251.4] | 2 [2, 2] |
| GRU v1 (3 seeds) | 3 | 160.2 [158.9, 161.6] | 175.1 [173.3, 176.7] | 179.4 [178.9, 180.3] | 150.9 [148.8, 153.3] | 214.9 [214.4, 215.4] | 2 [2, 2] |

## turn_at_60s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 222] | 218 [214, 222] | 232 [228, 235] | 217 [215, 219] | 31 | 244 [243, 260] | 50 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 164 [162, 166] | 170 [165, 174] | 201 [198, 205] | 145 [142, 147] | 468 | 287 [275, 300] | 14 | 2 [2, 2] |
| GRU, seed 1 | 149 [146, 151] | 168 [163, 173] | 182 [178, 185] | 127 [124, 130] | 180 | 269 [255, 283] | 14 | 2 [2, 2] |
| GRU, seed 2 | 150 [147, 152] | 167 [162, 172] | 184 [180, 188] | 128 [125, 131] | 179 | 279 [265, 292] | 14 | 2 [2, 2] |
| GRU, seed 3 | 147 [145, 150] | 166 [161, 171] | 181 [177, 185] | 125 [122, 128] | 179 | 270 [256, 284] | 14 | 2 [2, 2] |
| GRU v1, seed 1 | 160 [158, 163] | 164 [159, 169] | 184 [180, 188] | 149 [146, 151] | 177 | 212 [206, 226] | 14 | 2 [2, 2] |
| GRU v1, seed 2 | 163 [161, 165] | 167 [162, 171] | 182 [178, 186] | 153 [150, 156] | 179 | 216 [206, 228] | 14 | 2 [2, 2] |
| GRU v1, seed 3 | 161 [159, 163] | 165 [160, 170] | 181 [177, 185] | 151 [149, 154] | 175 | 208 [202, 222] | 14 | 2 [2, 2] |

Turn from 60 s to 120 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 326.6 m = 1.5 x 217.8 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 148.5 [147.3, 149.7] | 167.1 [166.0, 168.2] | 182.0 [180.8, 183.6] | 126.8 [125.4, 128.1] | 272.7 [269.4, 278.6] | 2 [2, 2] |
| GRU v1 (3 seeds) | 3 | 161.4 [160.4, 162.8] | 165.4 [164.4, 166.7] | 182.6 [181.3, 184.2] | 151.0 [148.6, 153.1] | 212.0 [207.7, 215.9] | 2 [2, 2] |

## turn_at_80s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 223] | 217 [213, 220] | 233 [230, 237] | 217 [215, 219] | 32 | 245 [244, 261] | 48 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 165 [163, 167] | 158 [153, 162] | 201 [198, 205] | 149 [146, 152] | 469 | 293 [280, 305] | 14 | 2 [2, 2] |
| GRU, seed 1 | 149 [146, 151] | 157 [152, 161] | 180 [176, 184] | 127 [124, 131] | 178 | 269 [256, 282] | 14 | 2 [2, 2] |
| GRU, seed 2 | 149 [147, 152] | 156 [151, 160] | 182 [178, 186] | 128 [125, 132] | 182 | 278 [265, 291] | 14 | 2 [2, 2] |
| GRU, seed 3 | 148 [146, 151] | 155 [150, 160] | 180 [176, 184] | 127 [124, 130] | 177 | 271 [259, 284] | 14 | 2 [2, 2] |
| GRU v1, seed 1 | 170 [167, 172] | 164 [160, 168] | 210 [206, 215] | 150 [146, 153] | 179 | 306 [290, 323] | 16 | 2 [2, 2] |
| GRU v1, seed 2 | 183 [181, 186] | 166 [162, 170] | 236 [230, 242] | 161 [158, 165] | 172 | 394 [376, 413] | 18 | 2 [2, 2] |
| GRU v1, seed 3 | 172 [170, 174] | 164 [160, 169] | 218 [214, 223] | 150 [147, 153] | 178 | 355 [341, 373] | 18 | 2 [2, 2] |

Turn from 80 s to 140 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 325.3 m = 1.5 x 216.9 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 148.7 [148.1, 149.4] | 155.9 [155.0, 156.9] | 180.6 [179.9, 181.7] | 127.6 [126.9, 128.3] | 272.6 [268.7, 277.9] | 2 [2, 2] |
| GRU v1 (3 seeds) | 3 | 174.9 [169.6, 183.1] | 164.9 [164.3, 166.1] | 221.5 [210.4, 236.0] | 153.7 [149.8, 161.3] | 351.5 [306.3, 393.8] | 2 [2, 2] |

## turn_at_100s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 223] | 216 [213, 219] | 233 [229, 237] | 217 [215, 220] | 28 | 243 [242, 260] | 28 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 166 [164, 168] | 149 [146, 153] | 203 [199, 207] | 155 [152, 158] | 468 | 307 [294, 321] | 16 | 2 [2, 2] |
| GRU, seed 1 | 150 [148, 153] | 149 [145, 153] | 182 [178, 186] | 131 [128, 135] | 174 | 284 [270, 297] | 14 | 2 [2, 2] |
| GRU, seed 2 | 151 [148, 153] | 148 [144, 152] | 183 [179, 187] | 131 [128, 135] | 178 | 291 [276, 304] | 14 | 2 [2, 2] |
| GRU, seed 3 | 150 [147, 152] | 147 [143, 151] | 182 [178, 186] | 130 [127, 134] | 165 | 283 [269, 297] | 14 | 2 [2, 2] |
| GRU v1, seed 1 | 183 [180, 186] | 157 [153, 161] | 252 [245, 259] | 153 [150, 157] | 179 | 463 [443, 484] | 18 | 2 [2, 2] |
| GRU v1, seed 2 | 198 [195, 200] | 157 [153, 161] | 282 [276, 289] | 166 [162, 169] | 182 | 539 [520, 557] | 18 | 2 [2, 2] |
| GRU v1, seed 3 | 178 [176, 180] | 156 [152, 160] | 243 [237, 249] | 148 [145, 151] | 177 | 474 [452, 493] | 18 | 2 [2, 2] |

Turn from 100 s to 160 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 324.5 m = 1.5 x 216.3 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 150.2 [149.6, 150.6] | 148.2 [147.3, 149.0] | 182.4 [181.8, 183.0] | 131.0 [130.4, 131.5] | 285.8 [283.1, 290.7] | 2 [2, 2] |
| GRU v1 (3 seeds) | 3 | 186.2 [177.9, 197.8] | 156.9 [156.2, 157.4] | 259.2 [243.1, 282.4] | 155.7 [148.1, 165.5] | 492.0 [463.2, 539.1] | 2 [2, 2] |

## turn_at_120s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 222] | 217 [214, 219] | 233 [229, 236] | 217 [214, 219] | 32 | 249 [244, 263] | 60 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 166 [164, 167] | 144 [140, 147] | 201 [197, 205] | 162 [159, 165] | 463 | 301 [290, 318] | 14 | 2 [2, 2] |
| GRU, seed 1 | 150 [148, 152] | 143 [139, 147] | 180 [175, 184] | 135 [131, 138] | 178 | 281 [267, 296] | 14 | 2 [2, 2] |
| GRU, seed 2 | 150 [148, 152] | 142 [139, 146] | 182 [177, 186] | 134 [131, 138] | 182 | 290 [275, 305] | 14 | 2 [2, 2] |
| GRU, seed 3 | 150 [148, 152] | 142 [138, 146] | 181 [177, 186] | 135 [131, 139] | 182 | 284 [269, 298] | 14 | 2 [2, 2] |
| GRU v1, seed 1 | 189 [186, 192] | 149 [146, 153] | 276 [269, 284] | 154 [150, 157] | 164 | 531 [512, 551] | 18 | 2 [2, 2] |
| GRU v1, seed 2 | 202 [200, 205] | 150 [146, 154] | 301 [294, 308] | 168 [164, 172] | 180 | 589 [571, 606] | 18 | 2 [2, 2] |
| GRU v1, seed 3 | 179 [176, 181] | 148 [144, 152] | 256 [250, 262] | 143 [140, 146] | 178 | 515 [495, 534] | 18 | 2 [2, 2] |

Turn from 120 s to 180 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 324.8 m = 1.5 x 216.5 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 150.0 [149.9, 150.1] | 142.4 [141.6, 143.0] | 180.9 [179.8, 181.5] | 134.7 [134.4, 135.0] | 284.9 [281.3, 289.8] | 2 [2, 2] |
| GRU v1 (3 seeds) | 3 | 190.0 [178.6, 202.3] | 149.3 [148.4, 150.0] | 277.8 [255.9, 301.3] | 154.8 [143.0, 167.9] | 545.0 [515.3, 588.6] | 2 [2, 2] |

## turn_at_140s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 222] | 217 [214, 219] | 232 [228, 236] | 218 [214, 221] | 32 | 251 [245, 267] | 40 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 165 [163, 167] | 139 [136, 142] | 203 [199, 208] | 169 [166, 173] | 463 | 299 [288, 314] | 14 | 2 [2, 2] |
| GRU, seed 1 | 150 [148, 153] | 138 [134, 142] | 182 [177, 186] | 141 [136, 145] | 180 | 278 [263, 292] | 14 | 2 [2, 2] |
| GRU, seed 2 | 151 [148, 153] | 138 [134, 141] | 182 [178, 187] | 142 [138, 146] | 178 | 281 [266, 296] | 14 | 2 [2, 2] |
| GRU, seed 3 | 150 [148, 153] | 137 [134, 141] | 183 [178, 187] | 141 [136, 145] | 179 | 281 [265, 295] | 14 | 2 [2, 2] |
| GRU v1, seed 1 | 192 [190, 195] | 143 [140, 147] | 293 [286, 301] | 153 [148, 157] | 179 | 578 [559, 596] | 18 | 2 [2, 2] |
| GRU v1, seed 2 | 204 [201, 207] | 143 [140, 147] | 316 [309, 323] | 166 [162, 171] | 175 | 636 [620, 652] | 18 | 2 [2, 2] |
| GRU v1, seed 3 | 180 [178, 183] | 141 [138, 145] | 271 [264, 277] | 137 [133, 142] | 180 | 560 [542, 578] | 18 | 2 [2, 2] |

Turn from 140 s to 200 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 324.8 m = 1.5 x 216.5 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 150.5 [150.3, 150.7] | 137.7 [137.1, 138.1] | 182.2 [181.6, 182.6] | 141.1 [140.7, 141.7] | 279.9 [278.1, 281.0] | 2 [2, 2] |
| GRU v1 (3 seeds) | 3 | 192.1 [180.2, 203.8] | 142.6 [141.5, 143.3] | 293.2 [270.6, 315.9] | 152.1 [137.4, 166.2] | 591.2 [559.7, 636.2] | 2 [2, 2] |
