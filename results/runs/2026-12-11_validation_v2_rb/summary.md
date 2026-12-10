# Run 2026-12-11_validation_v2_rb

- Config: Phase 7: classical, upper bound, K0 and the learned filters on validation of data v2_rb
- Git commit: ca0557b554da06f067fb9c134ab7eef0e9ac10d7
- Created: 2026-12-10T21:52:34+00:00

## validation

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, low q | 1216 [1173, 1260] | 619 [580, 659] | 1505 [1455, 1558] | 1458 [1402, 1511] | 35 |
| KF, high q | 245 [238, 252] | 175 [171, 179] | 312 [301, 323] | 232 [225, 239] | 34 |
| KF, best q | 219 [215, 224] | 200 [196, 205] | 244 [237, 251] | 211 [207, 216] | 35 |
| IMM, 2 CV modes (proposal) | 218 [212, 224] | 140 [136, 144] | 281 [272, 290] | 216 [210, 222] | 117 |
| IMM, CV + CT (7 modes) | 155 [151, 158] | 124 [121, 128] | 173 [169, 177] | 171 [167, 175] | 525 |
| Upper bound (known maneuvers) | 81 [79, 83] | 85 [82, 89] | 78 [75, 81] | 78 [75, 81] | 39 |
| K0 (before training) | 220 [215, 225] | 201 [196, 206] | 244 [238, 251] | 212 [207, 217] | 37 |
| GRU, seed 1 | 139 [136, 142] | 114 [110, 118] | 157 [153, 161] | 147 [143, 151] | 378 |
| GRU, seed 2 | 138 [135, 142] | 114 [111, 119] | 157 [153, 160] | 146 [142, 150] | 431 |
| GRU, seed 3 | 138 [135, 141] | 114 [111, 118] | 156 [153, 160] | 145 [141, 149] | 341 |
| Transformer, seed 1 | 140 [137, 143] | 116 [112, 120] | 158 [154, 162] | 147 [143, 151] | 607 |
| Transformer, seed 2 | 139 [136, 142] | 114 [111, 118] | 158 [154, 162] | 147 [143, 150] | 620 |
| Transformer, seed 3 | 140 [137, 143] | 116 [113, 120] | 159 [155, 163] | 147 [144, 151] | 829 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| GRU (3 seeds) | 3 | 138.4 [138.0, 138.7] | 114.4 [114.2, 114.5] | 156.5 [156.2, 156.8] | 146.0 [145.2, 146.9] |
| Transformer (3 seeds) | 3 | 139.8 [139.1, 140.4] | 115.7 [114.4, 116.4] | 158.3 [157.9, 159.0] | 147.0 [146.5, 147.3] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | 1020.32 | 41.85 | 2216.37 | 882.08 |
| KF, high q | 5.49 | 2.14 | 10.67 | 3.45 |
| KF, best q | 2.83 | 2.21 | 3.83 | 2.37 |
| IMM, 2 CV modes (proposal) | 5.25 | 1.84 | 10.48 | 3.24 |
| IMM, CV + CT (7 modes) | 4.23 | 2.09 | 6.81 | 3.98 |
| Upper bound (known maneuvers) | 3.98 | 4.02 | 3.95 | 3.96 |

Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the bound that a method closes, in %; a group counts with the mean RMSE of its members.

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, low q | -720 | -365 | -758 | -933 |
| KF, high q | -19 | 22 | -41 | -15 |
| KF, best q | 0 | 0 | 0 | 0 |
| IMM, 2 CV modes (proposal) | 1 | 53 | -22 | -3 |
| IMM, CV + CT (7 modes) | 47 | 66 | 43 | 30 |
| Upper bound (known maneuvers) | 100 | 100 | 100 | 100 |
| K0 (before training) | -0 | -1 | -0 | -1 |
| GRU, seed 1 | 58 | 75 | 53 | 48 |
| GRU, seed 2 | 59 | 75 | 53 | 49 |
| GRU, seed 3 | 59 | 75 | 53 | 50 |
| Transformer, seed 1 | 57 | 73 | 52 | 48 |
| Transformer, seed 2 | 58 | 75 | 52 | 49 |
| Transformer, seed 3 | 57 | 73 | 51 | 48 |
| GRU (3 seeds) | 59 | 75 | 53 | 49 |
| Transformer (3 seeds) | 58 | 74 | 52 | 48 |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 13015 | 13072 | 12297 | 11401 |
| KF, low q | 1119 [1044, 1200] | 1542 [1448, 1639] | 1632 [1546, 1717] | 1693 [1608, 1772] |
| KF, high q | 220 [210, 230] | 282 [267, 297] | 341 [322, 362] | 392 [371, 412] |
| KF, best q | 212 [204, 221] | 233 [222, 243] | 253 [242, 266] | 279 [265, 292] |
| IMM, 2 CV modes (proposal) | 218 [208, 228] | 260 [248, 273] | 301 [285, 318] | 340 [323, 357] |
| IMM, CV + CT (7 modes) | 165 [158, 172] | 176 [169, 184] | 174 [167, 181] | 177 [169, 185] |
| Upper bound (known maneuvers) | 85 [77, 92] | 77 [72, 82] | 75 [70, 80] | 74 [69, 80] |
| K0 (before training) | 212 [204, 221] | 233 [223, 243] | 253 [242, 266] | 279 [266, 293] |
| GRU, seed 1 | 154 [148, 161] | 156 [149, 164] | 157 [151, 163] | 161 [154, 167] |
| GRU, seed 2 | 153 [146, 160] | 158 [151, 166] | 156 [149, 162] | 160 [154, 167] |
| GRU, seed 3 | 152 [145, 159] | 157 [150, 165] | 155 [149, 162] | 161 [154, 167] |
| Transformer, seed 1 | 154 [148, 161] | 158 [152, 166] | 158 [152, 165] | 161 [155, 168] |
| Transformer, seed 2 | 154 [147, 161] | 160 [153, 168] | 158 [151, 164] | 161 [154, 167] |
| Transformer, seed 3 | 155 [149, 162] | 160 [153, 167] | 159 [153, 166] | 163 [157, 169] |
