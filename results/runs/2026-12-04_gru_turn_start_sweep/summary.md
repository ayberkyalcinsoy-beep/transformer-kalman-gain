# Run 2026-12-04_gru_turn_start_sweep

In the comparison run [2026-12-04_compare_gru](../2026-12-04_compare_gru/summary.md) the GRU
beats every classical filter on the validation set, in its turns too. On Test-E it is worse than
"KF, best q" and the IMM in the turn, and its three seeds disagree there.

Test-E flies 120 s straight before its turn. In the training data (configs/datasets.yaml) the
first turn starts 30–60 s after the start of a track, the straight legs between turns last
20–80 s, and 10% of the tracks never turn. A training track with no turn in its first 60 s is
therefore one that never turns, and a turn after more than 80 s of straight flight does not
occur. The hypothesis: the GRU has learned this rule, and on Test-E it trusts the straight
flight too long.

This run flies the Test-E scenario with the turn moved:

- 110 m/s, 3°/s for 60 s (180°), the position radar with σ = 250 m, 270 s (135 steps).
- Straight flight before the turn: 40, 60, 80, 100, 120 (as in Test-E) or 140 s.
- 300 runs per start time, seed 4242. Every run has its own noise streams, and a run has the same
  noise at every start time.
- The windows of Test-E around the turn (before, in, after), with the burn-in of the random sets
  (20 s) instead of 60 s, so that a turn at 40 s has a window before it. The recovery threshold
  is 1.5 times the RMSE of "KF, best q" before the turn, as in Test-E.

The methods are those of configs/compare_gru.yaml, without "KF, fixed gain K0", which equals
"KF, best q" here. Two models of the GRU search with the first 10,000 training tracks are added:
h128_l1, the network selected with 30,000 tracks, and h64_l1_lr3e-3, the setting selected with
10,000 tracks.

The script and its output are in `scripts/` and `logs/`, the numbers in `sweep.json`, the figure
in `figures/`. It ran on commit 864fb7f from the repository root with

    python results/runs/2026-12-04_gru_turn_start_sweep/scripts/turn_start_sweep.py results/runs/2026-12-04_gru_turn_start_sweep

It ran twice; between the runs only the labels of the figure changed, and the results are
identical.

![RMSE in the turn and peak error by the start of the turn](figures/turn_start_sweep.png)

RMSE in the turn (m), by the start of the turn, with the 95% bootstrap interval:

| Method | 40 s | 60 s | 80 s | 100 s | 120 s | 140 s |
|---|---|---|---|---|---|---|
| KF, best q | 230 [226, 234] | 232 [228, 235] | 233 [230, 237] | 233 [229, 237] | 233 [229, 236] | 232 [228, 236] |
| IMM, CV + CT (7 modes) | 196 [192, 200] | 196 [192, 199] | 195 [191, 199] | 196 [192, 200] | 196 [192, 200] | 197 [193, 202] |
| GRU, seed 1 | 180 [176, 184] | 184 [180, 188] | 210 [206, 215] | 252 [245, 259] | 276 [269, 284] | 293 [286, 301] |
| GRU, seed 2 | 179 [175, 183] | 182 [178, 186] | 236 [230, 242] | 282 [276, 289] | 301 [294, 308] | 316 [309, 323] |
| GRU, seed 3 | 179 [175, 183] | 181 [177, 185] | 218 [214, 223] | 243 [237, 249] | 256 [250, 262] | 271 [264, 277] |
| GRU (10,000 tracks), h128_l1 | 185 [181, 190] | 186 [182, 191] | 206 [201, 210] | 249 [242, 255] | 283 [276, 291] | 309 [302, 318] |
| GRU (10,000 tracks), h64_l1_lr3e-3 | 184 [180, 189] | 189 [185, 193] | 209 [204, 213] | 254 [246, 262] | 277 [268, 286] | 297 [288, 305] |

Peak error (m), by the start of the turn:

| Method | 40 s | 60 s | 80 s | 100 s | 120 s | 140 s |
|---|---|---|---|---|---|---|
| KF, best q | 254 [245, 271] | 244 [243, 260] | 245 [244, 261] | 243 [242, 260] | 249 [244, 263] | 251 [245, 267] |
| IMM, CV + CT (7 modes) | 248 [234, 264] | 255 [243, 268] | 256 [244, 268] | 266 [255, 279] | 262 [249, 277] | 257 [246, 273] |
| GRU, seed 1 | 214 [208, 226] | 212 [206, 226] | 306 [290, 323] | 463 [443, 484] | 531 [512, 551] | 578 [559, 596] |
| GRU, seed 2 | 215 [209, 228] | 216 [206, 228] | 394 [376, 413] | 539 [520, 557] | 589 [571, 606] | 636 [620, 652] |
| GRU, seed 3 | 215 [208, 227] | 208 [202, 222] | 355 [341, 373] | 474 [452, 493] | 515 [495, 534] | 560 [542, 578] |
| GRU (10,000 tracks), h128_l1 | 220 [213, 233] | 216 [209, 229] | 283 [268, 300] | 425 [404, 446] | 510 [488, 530] | 574 [555, 593] |
| GRU (10,000 tracks), h64_l1_lr3e-3 | 210 [207, 224] | 217 [208, 231] | 293 [279, 310] | 427 [407, 449] | 488 [464, 512] | 543 [522, 564] |

Findings:

- With the turn at 40 or 60 s, inside the range of the training tracks, the three seeds are the
  best method in the turn: 179–184 m, against 196 m for the IMM and 230–232 m for "KF, best q".
  Their peak error is 208–216 m, against 244–255 m. The seeds agree within 3 m in the turn.
- From 80 s on, the error of every GRU grows with the straight flight before the turn. In the
  turn the seeds give 210–236 m at 80 s, 243–282 m at 100 s, 256–301 m at 120 s and 271–316 m at
  140 s; their peak error at 120 s is 515–589 m. "KF, best q" (230–233 m) and the IMM
  (195–197 m) do not change with the start time: they keep no memory of how long the target has
  flown straight.
- At 120 s this repeats Test-E with other noise: 256–301 m in the turn; Test-E gave 264–307 m.
- The seeds disagree only outside the range of the training tracks (at 120 s: 256–301 m), where
  the data does not constrain what the network does.
- The two models trained with 10,000 tracks follow the same curve (283 and 277 m at 120 s).
  Three times more data from the same generator did not change it.
- The GRU has learned the timing of the training generator: after a long straight flight it
  treats the track as one that never turns and keeps its gain small. This is not memorization of
  training tracks: it holds on every track of that generator, the validation set included, so
  the selection on the validation set cannot see it. Real flights do not follow this rule.
