# Run 2026-12-06_transformer_v2_turn_start_sweep

- Config: Phase 4: the Test-E turn started after 40–140 s of straight flight, the transformer and the GRU trained on data v2
- Git commit: f021d0e0ac7338284f69fcadad3c37d868ffe92a
- Created: 2026-12-05T21:17:30+00:00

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
| Transformer, seed 1 | 188 [183, 192] | 183 [179, 187] | 183 [179, 187] | 184 [180, 188] | 184 [179, 188] | 184 [180, 189] |
| Transformer, seed 2 | 188 [184, 192] | 182 [178, 187] | 182 [178, 186] | 183 [179, 187] | 181 [177, 186] | 182 [178, 186] |
| Transformer, seed 3 | 188 [183, 192] | 184 [180, 188] | 183 [179, 187] | 184 [180, 188] | 183 [178, 187] | 184 [180, 188] |

Peak error (m), by the start of the turn:

| Method | 40 s | 60 s | 80 s | 100 s | 120 s | 140 s |
|---|---|---|---|---|---|---|
| KF, best q | 254 [245, 271] | 244 [243, 260] | 245 [244, 261] | 243 [242, 260] | 249 [244, 263] | 251 [245, 267] |
| IMM, CV + CT (7 modes) | 260 [247, 277] | 287 [275, 300] | 293 [280, 305] | 307 [294, 321] | 301 [290, 318] | 299 [288, 314] |
| GRU, seed 1 | 237 [227, 254] | 269 [255, 283] | 269 [256, 282] | 284 [270, 297] | 281 [267, 296] | 278 [263, 292] |
| GRU, seed 2 | 251 [240, 266] | 279 [265, 292] | 278 [265, 291] | 291 [276, 304] | 290 [275, 305] | 281 [266, 296] |
| GRU, seed 3 | 241 [230, 256] | 270 [256, 284] | 271 [259, 284] | 283 [269, 297] | 284 [269, 298] | 281 [265, 295] |
| Transformer, seed 1 | 251 [240, 266] | 269 [255, 283] | 270 [258, 284] | 281 [267, 294] | 285 [271, 300] | 281 [265, 295] |
| Transformer, seed 2 | 249 [238, 264] | 268 [255, 282] | 268 [256, 281] | 280 [266, 294] | 278 [264, 292] | 275 [260, 288] |
| Transformer, seed 3 | 246 [235, 261] | 271 [257, 285] | 270 [257, 284] | 280 [266, 294] | 278 [264, 292] | 278 [262, 292] |

Spread: how much the worst RMSE in the turn exceeds the best one, over the start times.

| Method | Best (m) | at (s) | Worst (m) | at (s) | Spread |
|---|---|---|---|---|---|
| KF, best q | 230.0 | 40 | 233.1 | 100 | +1.3 % |
| IMM, CV + CT (7 modes) | 199.1 | 40 | 203.3 | 140 | +2.1 % |
| GRU, seed 1 | 179.8 | 120 | 184.5 | 40 | +2.6 % |
| GRU, seed 2 | 181.5 | 120 | 186.3 | 40 | +2.6 % |
| GRU, seed 3 | 180.1 | 80 | 182.9 | 40 | +1.5 % |
| Transformer, seed 1 | 182.6 | 80 | 187.8 | 40 | +2.9 % |
| Transformer, seed 2 | 181.4 | 120 | 187.9 | 40 | +3.6 % |
| Transformer, seed 3 | 182.6 | 120 | 187.5 | 40 | +2.7 % |

# Every start time

## turn_at_40s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 220 [219, 222] | 220 [214, 226] | 230 [226, 234] | 217 [215, 219] | 32 | 254 [245, 271] | 28 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 161 [159, 163] | 188 [181, 194] | 199 [195, 203] | 142 [139, 144] | 489 | 260 [247, 277] | 18 | 2 [2, 2] |
| GRU, seed 1 | 148 [145, 150] | 185 [179, 192] | 185 [180, 189] | 127 [124, 130] | 213 | 237 [227, 254] | 14 | 2 [2, 2] |
| GRU, seed 2 | 148 [146, 150] | 184 [177, 190] | 186 [182, 191] | 127 [124, 129] | 300 | 251 [240, 266] | 14 | 2 [2, 2] |
| GRU, seed 3 | 146 [144, 148] | 184 [177, 190] | 183 [178, 187] | 125 [122, 127] | 209 | 241 [230, 256] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 149 [147, 151] | 186 [180, 193] | 188 [183, 192] | 127 [124, 129] | 652 | 251 [240, 266] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 150 [148, 152] | 186 [180, 193] | 188 [184, 192] | 129 [126, 131] | 532 | 249 [238, 264] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 150 [148, 152] | 188 [181, 195] | 188 [183, 192] | 128 [126, 131] | 580 | 246 [235, 261] | 14 | 2 [2, 2] |

Turn from 40 s to 100 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 330.1 m = 1.5 x 220.1 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 147.3 [146.0, 148.0] | 184.2 [183.5, 185.3] | 184.6 [182.9, 186.3] | 126.0 [124.8, 126.7] | 243.2 [237.0, 251.4] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 149.6 [148.8, 150.0] | 186.8 [186.1, 187.9] | 187.7 [187.5, 187.9] | 127.9 [126.6, 128.7] | 248.5 [245.8, 250.9] | 2 [2, 2] |

## turn_at_60s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 222] | 218 [214, 222] | 232 [228, 235] | 217 [215, 219] | 32 | 244 [243, 260] | 50 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 164 [162, 166] | 170 [165, 174] | 201 [198, 205] | 145 [142, 147] | 520 | 287 [275, 300] | 14 | 2 [2, 2] |
| GRU, seed 1 | 149 [146, 151] | 168 [163, 173] | 182 [178, 185] | 127 [124, 130] | 213 | 269 [255, 283] | 14 | 2 [2, 2] |
| GRU, seed 2 | 150 [147, 152] | 167 [162, 172] | 184 [180, 188] | 128 [125, 131] | 215 | 279 [265, 292] | 14 | 2 [2, 2] |
| GRU, seed 3 | 147 [145, 150] | 166 [161, 171] | 181 [177, 185] | 125 [122, 128] | 279 | 270 [256, 284] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 150 [148, 152] | 168 [163, 173] | 183 [179, 187] | 129 [126, 132] | 469 | 269 [255, 283] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 150 [148, 153] | 168 [163, 173] | 182 [178, 187] | 130 [127, 133] | 475 | 268 [255, 282] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 151 [149, 153] | 170 [165, 175] | 184 [180, 188] | 130 [127, 133] | 532 | 271 [257, 285] | 14 | 2 [2, 2] |

Turn from 60 s to 120 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 326.6 m = 1.5 x 217.8 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 148.5 [147.3, 149.7] | 167.1 [166.0, 168.2] | 182.0 [180.8, 183.6] | 126.8 [125.4, 128.1] | 272.7 [269.4, 278.6] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 150.6 [150.1, 151.2] | 168.8 [167.9, 170.0] | 183.1 [182.3, 183.9] | 129.5 [128.7, 130.1] | 269.5 [268.3, 271.3] | 2 [2, 2] |

## turn_at_80s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 223] | 217 [213, 220] | 233 [230, 237] | 217 [215, 219] | 74 | 245 [244, 261] | 48 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 165 [163, 167] | 158 [153, 162] | 201 [198, 205] | 149 [146, 152] | 699 | 293 [280, 305] | 14 | 2 [2, 2] |
| GRU, seed 1 | 149 [146, 151] | 157 [152, 161] | 180 [176, 184] | 127 [124, 131] | 242 | 269 [256, 282] | 14 | 2 [2, 2] |
| GRU, seed 2 | 149 [147, 152] | 156 [151, 160] | 182 [178, 186] | 128 [125, 132] | 211 | 278 [265, 291] | 14 | 2 [2, 2] |
| GRU, seed 3 | 148 [146, 151] | 155 [150, 160] | 180 [176, 184] | 127 [124, 130] | 212 | 271 [259, 284] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 151 [149, 154] | 157 [153, 161] | 183 [179, 187] | 131 [128, 135] | 480 | 270 [258, 284] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 151 [148, 153] | 156 [152, 161] | 182 [178, 186] | 131 [128, 135] | 468 | 268 [256, 281] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 152 [150, 155] | 158 [154, 163] | 183 [179, 187] | 132 [129, 135] | 476 | 270 [257, 284] | 14 | 2 [2, 2] |

Turn from 80 s to 140 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 325.3 m = 1.5 x 216.9 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 148.7 [148.1, 149.4] | 155.9 [155.0, 156.9] | 180.6 [179.9, 181.7] | 127.6 [126.9, 128.3] | 272.6 [268.7, 277.9] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 151.4 [150.8, 152.1] | 157.3 [156.5, 158.4] | 182.5 [181.6, 183.3] | 131.4 [131.1, 132.0] | 269.3 [267.7, 270.2] | 2 [2, 2] |

## turn_at_100s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 223] | 216 [213, 219] | 233 [229, 237] | 217 [215, 220] | 74 | 243 [242, 260] | 28 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 166 [164, 168] | 149 [146, 153] | 203 [199, 207] | 155 [152, 158] | 722 | 307 [294, 321] | 16 | 2 [2, 2] |
| GRU, seed 1 | 150 [148, 153] | 149 [145, 153] | 182 [178, 186] | 131 [128, 135] | 222 | 284 [270, 297] | 14 | 2 [2, 2] |
| GRU, seed 2 | 151 [148, 153] | 148 [144, 152] | 183 [179, 187] | 131 [128, 135] | 213 | 291 [276, 304] | 14 | 2 [2, 2] |
| GRU, seed 3 | 150 [147, 152] | 147 [143, 151] | 182 [178, 186] | 130 [127, 134] | 211 | 283 [269, 297] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 153 [151, 156] | 149 [145, 153] | 184 [180, 188] | 137 [133, 140] | 516 | 281 [267, 294] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 153 [150, 155] | 149 [145, 153] | 183 [179, 187] | 136 [133, 140] | 582 | 280 [266, 294] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 154 [151, 156] | 150 [146, 154] | 184 [180, 188] | 137 [134, 141] | 539 | 280 [266, 294] | 14 | 2 [2, 2] |

Turn from 100 s to 160 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 324.5 m = 1.5 x 216.3 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 150.2 [149.6, 150.6] | 148.2 [147.3, 149.0] | 182.4 [181.8, 183.0] | 131.0 [130.4, 131.5] | 285.8 [283.1, 290.7] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 153.2 [152.6, 153.7] | 149.5 [148.8, 150.3] | 183.8 [183.2, 184.3] | 136.6 [136.2, 137.1] | 280.4 [280.1, 280.7] | 2 [2, 2] |

## turn_at_120s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 222] | 217 [214, 219] | 233 [229, 236] | 217 [214, 219] | 32 | 249 [244, 263] | 60 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 166 [164, 167] | 144 [140, 147] | 201 [197, 205] | 162 [159, 165] | 569 | 301 [290, 318] | 14 | 2 [2, 2] |
| GRU, seed 1 | 150 [148, 152] | 143 [139, 147] | 180 [175, 184] | 135 [131, 138] | 201 | 281 [267, 296] | 14 | 2 [2, 2] |
| GRU, seed 2 | 150 [148, 152] | 142 [139, 146] | 182 [177, 186] | 134 [131, 138] | 198 | 290 [275, 305] | 14 | 2 [2, 2] |
| GRU, seed 3 | 150 [148, 152] | 142 [138, 146] | 181 [177, 186] | 135 [131, 139] | 210 | 284 [269, 298] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 153 [151, 155] | 144 [140, 148] | 184 [179, 188] | 140 [137, 144] | 451 | 285 [271, 300] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 152 [150, 154] | 143 [139, 147] | 181 [177, 186] | 140 [137, 144] | 520 | 278 [264, 292] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 153 [151, 156] | 144 [140, 148] | 183 [178, 187] | 141 [138, 144] | 602 | 278 [264, 292] | 14 | 2 [2, 2] |

Turn from 120 s to 180 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 324.8 m = 1.5 x 216.5 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 150.0 [149.9, 150.1] | 142.4 [141.6, 143.0] | 180.9 [179.8, 181.5] | 134.7 [134.4, 135.0] | 284.9 [281.3, 289.8] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 152.9 [152.2, 153.3] | 143.7 [143.1, 144.2] | 182.6 [181.4, 183.6] | 140.6 [140.3, 141.2] | 280.2 [277.6, 285.1] | 2 [2, 2] |

## turn_at_140s

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 222] | 217 [214, 219] | 232 [228, 236] | 218 [214, 221] | 74 | 251 [245, 267] | 40 | 2 [2, 2] |
| IMM, CV + CT (7 modes) | 165 [163, 167] | 139 [136, 142] | 203 [199, 208] | 169 [166, 173] | 525 | 299 [288, 314] | 14 | 2 [2, 2] |
| GRU, seed 1 | 150 [148, 153] | 138 [134, 142] | 182 [177, 186] | 141 [136, 145] | 287 | 278 [263, 292] | 14 | 2 [2, 2] |
| GRU, seed 2 | 151 [148, 153] | 138 [134, 141] | 182 [178, 187] | 142 [138, 146] | 397 | 281 [266, 296] | 14 | 2 [2, 2] |
| GRU, seed 3 | 150 [148, 153] | 137 [134, 141] | 183 [178, 187] | 141 [136, 145] | 216 | 281 [265, 295] | 14 | 2 [2, 2] |
| Transformer, seed 1 | 153 [151, 155] | 139 [135, 143] | 184 [180, 189] | 146 [142, 150] | 471 | 281 [265, 295] | 14 | 2 [2, 2] |
| Transformer, seed 2 | 152 [150, 155] | 138 [135, 142] | 182 [178, 186] | 147 [143, 151] | 483 | 275 [260, 288] | 14 | 2 [2, 2] |
| Transformer, seed 3 | 153 [151, 156] | 139 [136, 143] | 184 [180, 188] | 148 [144, 152] | 542 | 278 [262, 292] | 14 | 2 [2, 2] |

Turn from 140 s to 200 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 324.8 m = 1.5 x 216.5 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 150.5 [150.3, 150.7] | 137.7 [137.1, 138.1] | 182.2 [181.6, 182.6] | 141.1 [140.7, 141.7] | 279.9 [278.1, 281.0] | 2 [2, 2] |
| Transformer (3 seeds) | 3 | 152.9 [152.4, 153.4] | 138.9 [138.5, 139.2] | 183.5 [182.3, 184.4] | 147.0 [146.1, 147.9] | 277.7 [274.7, 280.7] | 2 [2, 2] |
