# Run 2026-12-09_speed_change_real

- Config: Phase 6: the error by the change of ground speed within a real segment (post hoc)
- Git commit: 8a4bbad117887df750f55c6ca3bdde457e61ad64
- Created: 2026-12-09T07:03:31+00:00

Run read: results/runs/2026-12-09_real_adapted_validation_v2

## real_validation

161 segments; speed change median 28.4 m/s, 90th percentile 42.2 m/s. Position RMSE after the burn-in (m) by equal-count bins of the speed change; for seeds, the mean of their RMSEs.

| Speed change (m/s) | Segments | KF, best q | IMM, CV + CT (7 modes) | GRU (3 seeds) | Transformer (3 seeds) | KF, best q (real) | IMM, CV + CT (7 modes, real) | GRU, fine-tuned (3 seeds) | Transformer, fine-tuned (3 seeds) |
|---|---|---|---|---|---|---|---|---|---|
| 15.7-26.0 | 54 | 216 | 144 | 140 | 138 | 175 | 140 | 146 | 140 |
| 26.0-33.3 | 54 | 216 | 147 | 155 | 148 | 173 | 143 | 149 | 144 |
| 33.4-59.8 | 53 | 219 | 163 | 221 | 185 | 193 | 159 | 163 | 165 |

Correlation over segments between the speed change and the excess RMSE over IMM, CV + CT (7 modes):

- KF, best q: -0.41
- IMM, CV + CT (7 modes): -
- GRU (3 seeds): +0.68
- Transformer (3 seeds): +0.61
- KF, best q (real): -0.04
- IMM, CV + CT (7 modes, real): +0.01
- GRU, fine-tuned (3 seeds): -0.16
- Transformer, fine-tuned (3 seeds): +0.18

Run read: results/runs/2026-12-09_real_test_v2

## real_test

284 segments; speed change median 48.2 m/s, 90th percentile 70.4 m/s. Position RMSE after the burn-in (m) by equal-count bins of the speed change; for seeds, the mean of their RMSEs.

| Speed change (m/s) | Segments | KF, best q | IMM, CV + CT (7 modes) | GRU (3 seeds) | Transformer (3 seeds) | KF, best q (real) | IMM, CV + CT (7 modes, real) | GRU, fine-tuned (3 seeds) | Transformer, fine-tuned (3 seeds) |
|---|---|---|---|---|---|---|---|---|---|
| 20.3-40.3 | 95 | 215 | 152 | 187 | 163 | 175 | 150 | 155 | 150 |
| 40.5-56.0 | 95 | 218 | 161 | 246 | 193 | 180 | 160 | 165 | 163 |
| 56.0-103.0 | 94 | 218 | 180 | 348 | 241 | 180 | 180 | 181 | 182 |

Correlation over segments between the speed change and the excess RMSE over IMM, CV + CT (7 modes):

- KF, best q: -0.55
- IMM, CV + CT (7 modes): -
- GRU (3 seeds): +0.79
- Transformer (3 seeds): +0.73
- KF, best q (real): -0.52
- IMM, CV + CT (7 modes, real): +0.20
- GRU, fine-tuned (3 seeds): -0.00
- Transformer, fine-tuned (3 seeds): +0.18

Run read: results/runs/2026-12-09_real_test_v2

## real_test_slow

195 segments; speed change median 79.9 m/s, 90th percentile 118.7 m/s. Position RMSE after the burn-in (m) by equal-count bins of the speed change; for seeds, the mean of their RMSEs.

| Speed change (m/s) | Segments | KF, best q | IMM, CV + CT (7 modes) | GRU (3 seeds) | Transformer (3 seeds) | KF, best q (real) | IMM, CV + CT (7 modes, real) | GRU, fine-tuned (3 seeds) | Transformer, fine-tuned (3 seeds) |
|---|---|---|---|---|---|---|---|---|---|
| 19.8-67.6 | 65 | 218 | 167 | 310 | 245 | 184 | 167 | 217 | 208 |
| 67.8-95.3 | 65 | 216 | 191 | 434 | 284 | 200 | 195 | 227 | 224 |
| 95.9-149.0 | 65 | 221 | 211 | 503 | 323 | 207 | 217 | 269 | 256 |

Correlation over segments between the speed change and the excess RMSE over IMM, CV + CT (7 modes):

- KF, best q: -0.71
- IMM, CV + CT (7 modes): -
- GRU (3 seeds): +0.73
- Transformer (3 seeds): +0.50
- KF, best q (real): -0.35
- IMM, CV + CT (7 modes, real): +0.40
- GRU, fine-tuned (3 seeds): +0.08
- Transformer, fine-tuned (3 seeds): +0.11
