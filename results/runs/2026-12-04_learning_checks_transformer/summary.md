# Run 2026-12-04_learning_checks_transformer

| Check | Question | Passed | Finding |
|---|---|---|---|
| 1 | With dK = 0, is the learned filter the Kalman filter with the fixed gain K0? | yes | largest position difference 0.00854 m on 1000 validation tracks (allowed: 0.1 m); RMSE after the burn-in 233.99 m and 233.99 m |
| 2 | Can the network memorize 16 training tracks? | yes | RMSE on those tracks after the burn-in: 232.1 m before training, 11.4 m at epoch 1954 of 2000 (5% of the start; needed: 50% or less) |
| 3 | Trained on tracks without turns, does it approach the low-q Kalman filter? | yes | RMSE after the burn-in on 109 validation tracks without turns: 98.5 m, against 116.2 m (KF, low q) and 215.3 m (KF, fixed gain K0); it closes 118% of the gap (needed: 80%) |
| 6 | Does one seed give one training on this device? | yes | seed 1 twice: the same losses and weights; seed 2: different losses (2000 training tracks, 2 epochs) |

Checks 4 and 5 are unit tests (tests/test_learned_filter.py).

| | |
|---|---|
| Config | Phase 4: learning checks 1, 2, 3 and 6 with the transformer gain |
| Model | Phase 4: transformer gain on data v2, K = K0 + dK, 30,000 training tracks |
| Seed | 1 |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Git commit | 22121ced93ac112b263ef9bf4cfc45f9ba78580a |
| Created | 2026-12-04T10:21:52+00:00 |

![Check 2](figures/check2_learning_curve.png)

![Check 3](figures/check3_learning_curve.png)

![Check 3, error at every step](figures/check3_step_rmse.png)
