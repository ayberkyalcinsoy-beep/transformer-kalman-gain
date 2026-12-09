# Run 2026-12-09_ablation_v2

- Config: Phase 5, ablation: the transformer with K0 + ΔK and with ΔK alone (30k tracks), on validation, Test-A and Test-E
- Git commit: 211a7e021bfb0ffc3f2942da665f31456a15ba1f
- Created: 2026-12-09T05:26:55+00:00

## validation

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, best q | 232 [231, 234] | 215 [214, 216] | 255 [252, 257] | 225 [223, 227] | 39 |
| Transformer K0 + ΔK, seed 1 | 169 [168, 171] | 132 [130, 134] | 195 [193, 196] | 184 [182, 186] | 830 |
| Transformer K0 + ΔK, seed 2 | 168 [167, 170] | 131 [129, 133] | 193 [191, 195] | 183 [180, 185] | 804 |
| Transformer K0 + ΔK, seed 3 | 170 [168, 171] | 132 [130, 134] | 196 [194, 198] | 183 [181, 186] | 770 |
| Transformer ΔK alone, seed 1 | 169 [168, 171] | 131 [129, 133] | 195 [193, 197] | 183 [181, 185] | 757 |
| Transformer ΔK alone, seed 2 | 169 [167, 170] | 131 [129, 133] | 194 [192, 195] | 184 [182, 186] | 709 |
| Transformer ΔK alone, seed 3 | 169 [168, 171] | 131 [129, 133] | 195 [193, 197] | 183 [181, 185] | 781 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer K0 + ΔK (3 seeds) | 3 | 169.1 [168.2, 169.7] | 131.5 [131.2, 131.7] | 194.5 [193.2, 195.8] | 183.2 [182.5, 183.7] |
| Transformer ΔK alone (3 seeds) | 3 | 168.9 [168.6, 169.2] | 131.1 [131.0, 131.1] | 194.5 [193.5, 195.1] | 183.4 [183.2, 183.6] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, best q | 2.89 | 2.13 | 4.09 | 2.38 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer ΔK alone, seed 1 | Transformer K0 + ΔK, seed 1 | -0 [-1, +0] (n.s.) | -1 [-1, +0] (n.s.) | +0 [-0, +1] (n.s.) | -0 [-1, +0] (n.s.) |
| Transformer ΔK alone, seed 2 | Transformer K0 + ΔK, seed 2 | +0 [-0, +1] (n.s.) | -0 [-1, +1] (n.s.) | +0 [-0, +1] (n.s.) | +1 [+0, +2] |
| Transformer ΔK alone, seed 3 | Transformer K0 + ΔK, seed 3 | -1 [-1, -0] | -1 [-1, +0] (n.s.) | -1 [-1, -0] | -0 [-1, +0] (n.s.) |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| ΔK alone vs K0 + ΔK | 3 | indistinguishable (-0.1 m, -0.1 %) | indistinguishable (-0.5 m, -0.3 %) | indistinguishable (-0.0 m, -0.0 %) | indistinguishable (+0.1 m, +0.1 %) |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 13015 | 13072 | 12297 | 11401 |
| KF, best q | 226 [223, 229] | 243 [239, 246] | 263 [258, 268] | 288 [283, 294] |
| Transformer K0 + ΔK, seed 1 | 188 [184, 191] | 192 [188, 195] | 197 [194, 201] | 202 [198, 206] |
| Transformer K0 + ΔK, seed 2 | 187 [183, 190] | 190 [187, 194] | 195 [192, 199] | 201 [197, 205] |
| Transformer K0 + ΔK, seed 3 | 189 [186, 193] | 193 [190, 197] | 198 [194, 202] | 204 [200, 208] |
| Transformer ΔK alone, seed 1 | 188 [184, 191] | 192 [189, 196] | 198 [194, 202] | 202 [198, 207] |
| Transformer ΔK alone, seed 2 | 188 [184, 191] | 191 [188, 195] | 195 [191, 199] | 201 [197, 205] |
| Transformer ΔK alone, seed 3 | 189 [185, 192] | 192 [189, 196] | 197 [193, 201] | 203 [199, 207] |

## test_a

1000 tracks of 150 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | straight | turn | post_turn | µs/step |
|---|---|---|---|---|---|
| KF, best q | 233 [232, 234] | 216 [215, 218] | 256 [254, 259] | 225 [223, 227] | 30 |
| Transformer K0 + ΔK, seed 1 | 169 [168, 171] | 133 [131, 134] | 195 [194, 197] | 183 [181, 185] | 733 |
| Transformer K0 + ΔK, seed 2 | 169 [167, 170] | 133 [131, 135] | 194 [192, 196] | 183 [180, 185] | 813 |
| Transformer K0 + ΔK, seed 3 | 169 [168, 171] | 132 [130, 134] | 196 [194, 198] | 183 [181, 186] | 774 |
| Transformer ΔK alone, seed 1 | 169 [168, 170] | 132 [130, 134] | 195 [193, 197] | 183 [181, 185] | 1101 |
| Transformer ΔK alone, seed 2 | 169 [167, 170] | 133 [131, 135] | 194 [192, 196] | 183 [181, 185] | 893 |
| Transformer ΔK alone, seed 3 | 169 [168, 171] | 132 [131, 134] | 195 [194, 197] | 183 [181, 185] | 675 |

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer K0 + ΔK (3 seeds) | 3 | 169.1 [168.6, 169.4] | 132.4 [131.8, 132.9] | 195.2 [193.8, 196.3] | 183.1 [182.6, 183.3] |
| Transformer ΔK alone (3 seeds) | 3 | 169.0 [168.7, 169.2] | 132.5 [132.4, 132.7] | 194.8 [194.1, 195.4] | 183.1 [183.0, 183.2] |

Mean NEES (4 for a consistent filter):

| Method | overall | straight | turn | post_turn |
|---|---|---|---|---|
| KF, best q | 2.92 | 2.16 | 4.18 | 2.39 |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| Transformer ΔK alone, seed 1 | Transformer K0 + ΔK, seed 1 | -0 [-1, +0] (n.s.) | -0 [-1, +1] (n.s.) | -0 [-1, +0] (n.s.) | -0 [-1, +1] (n.s.) |
| Transformer ΔK alone, seed 2 | Transformer K0 + ΔK, seed 2 | +0 [-0, +1] (n.s.) | -0 [-1, +1] (n.s.) | +0 [-0, +1] (n.s.) | +0 [-0, +1] (n.s.) |
| Transformer ΔK alone, seed 3 | Transformer K0 + ΔK, seed 3 | -0 [-1, +0] (n.s.) | +1 [+0, +1] | -1 [-1, -0] | -0 [-1, +0] (n.s.) |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | straight | turn | post_turn |
|---|---|---|---|---|---|
| ΔK alone vs K0 + ΔK | 3 | indistinguishable (-0.1 m, -0.1 %) | indistinguishable (+0.1 m, +0.1 %) | indistinguishable (-0.4 m, -0.2 %) | indistinguishable (+0.0 m, +0.0 %) |

RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:

| Method | 1-2 | 2-3 | 3-4 | 4-5 |
|---|---|---|---|---|
| steps | 13459 | 11884 | 12015 | 11937 |
| KF, best q | 229 [226, 232] | 245 [241, 248] | 265 [261, 269] | 286 [280, 291] |
| Transformer K0 + ΔK, seed 1 | 189 [185, 192] | 193 [190, 197] | 199 [196, 203] | 201 [197, 205] |
| Transformer K0 + ΔK, seed 2 | 188 [184, 191] | 192 [189, 195] | 197 [193, 200] | 199 [195, 203] |
| Transformer K0 + ΔK, seed 3 | 190 [186, 193] | 195 [191, 198] | 199 [196, 203] | 202 [198, 206] |
| Transformer ΔK alone, seed 1 | 189 [185, 192] | 192 [189, 196] | 198 [195, 202] | 200 [197, 204] |
| Transformer ΔK alone, seed 2 | 189 [185, 193] | 192 [188, 195] | 197 [193, 200] | 199 [195, 203] |
| Transformer ΔK alone, seed 3 | 190 [186, 193] | 194 [190, 197] | 198 [195, 202] | 200 [196, 204] |

## test_e

300 tracks of 135 steps, T = 2 s. Position RMSE in metres with the 95 % bootstrap interval.

| Method | overall | before_turn | in_turn | after_turn | µs/step | Peak (m) | Peak time (s) | Recovery (s) |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 223] | 218 [215, 221] | 232 [228, 236] | 216 [214, 219] | 26 | 250 [246, 267] | 52 | 2 [2, 2] |
| Transformer K0 + ΔK, seed 1 | 149 [146, 151] | 123 [118, 128] | 183 [179, 187] | 138 [135, 141] | 638 | 283 [269, 297] | 14 | 2 [2, 2] |
| Transformer K0 + ΔK, seed 2 | 148 [145, 150] | 122 [117, 126] | 182 [177, 186] | 138 [135, 141] | 690 | 278 [264, 292] | 14 | 2 [2, 2] |
| Transformer K0 + ΔK, seed 3 | 149 [147, 151] | 123 [119, 128] | 183 [179, 187] | 139 [136, 142] | 741 | 277 [262, 291] | 14 | 2 [2, 2] |
| Transformer ΔK alone, seed 1 | 149 [147, 151] | 122 [117, 126] | 185 [181, 189] | 138 [135, 141] | 742 | 285 [271, 300] | 14 | 2 [2, 2] |
| Transformer ΔK alone, seed 2 | 149 [147, 151] | 125 [120, 130] | 182 [177, 186] | 139 [136, 142] | 820 | 277 [263, 292] | 14 | 2 [2, 2] |
| Transformer ΔK alone, seed 3 | 149 [147, 151] | 124 [119, 129] | 184 [179, 188] | 138 [135, 141] | 756 | 280 [265, 294] | 14 | 2 [2, 2] |

Turn from 120 s to 180 s; peak time is counted from the start of the turn, recovery from its end. Recovery threshold 326.7 m = 1.5 x 217.8 m (RMSE of the reference filter before the turn), 3 steps in a row.

Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] over the members.

| Group | Members | overall | before_turn | in_turn | after_turn | Peak (m) | Recovery (s) |
|---|---|---|---|---|---|---|---|
| Transformer K0 + ΔK (3 seeds) | 3 | 148.4 [147.6, 149.0] | 122.7 [121.7, 123.3] | 182.6 [181.6, 183.1] | 138.2 [137.6, 139.2] | 279.2 [276.8, 283.0] | 2 [2, 2] |
| Transformer ΔK alone (3 seeds) | 3 | 149.0 [148.8, 149.1] | 123.6 [121.9, 124.9] | 183.5 [181.6, 185.2] | 138.3 [137.9, 138.9] | 280.8 [277.3, 285.4] | 2 [2, 2] |

Paired differences, RMSE of the first minus the second (m):

| First | Second | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|---|
| Transformer ΔK alone, seed 1 | Transformer K0 + ΔK, seed 1 | +0 [-1, +1] (n.s.) | -1 [-3, +0] (n.s.) | +2 [+1, +3] | +0 [-2, +2] (n.s.) |
| Transformer ΔK alone, seed 2 | Transformer K0 + ΔK, seed 2 | +1 [+0, +2] | +3 [+2, +5] | +0 [-1, +1] (n.s.) | +1 [-0, +3] (n.s.) |
| Transformer ΔK alone, seed 3 | Transformer K0 + ΔK, seed 3 | +0 [-1, +1] (n.s.) | +1 [-1, +2] (n.s.) | +1 [-0, +2] (n.s.) | -1 [-2, +0] (n.s.) |

n.s.: the interval contains 0, the difference is not significant.

Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below 0, worse when every one lies above, indistinguishable otherwise; with the mean difference in m and in % of the RMSE of the second.

| Verdict | Pairs | overall | before_turn | in_turn | after_turn |
|---|---|---|---|---|---|
| ΔK alone vs K0 + ΔK | 3 | indistinguishable (+0.6 m, +0.4 %) | indistinguishable (+1.0 m, +0.8 %) | indistinguishable (+0.9 m, +0.5 %) | indistinguishable (+0.1 m, +0.1 %) |
