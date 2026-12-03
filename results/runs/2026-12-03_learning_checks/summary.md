# Run 2026-12-03_learning_checks

| Check | Question | Passed | Finding |
|---|---|---|---|
| 1 | With dK = 0, is the learned filter the Kalman filter with the fixed gain K0? | yes | largest position difference 0.00854 m on 1000 validation tracks (allowed: 0.1 m); RMSE after the burn-in 233.99 m and 233.99 m |
| 2 | Can the network memorize 16 training tracks? | yes | RMSE on those tracks after the burn-in: 232.1 m before training, 49.1 m at epoch 1951 of 2000 (21% of the start; needed: 50% or less) |
| 3 | Trained on tracks without turns, does it approach the low-q Kalman filter? | yes | RMSE after the burn-in on 109 validation tracks without turns: 103.9 m, against 116.2 m (KF, low q) and 215.3 m (KF, fixed gain K0); it closes 112% of the gap (needed: 80%) |
| 6 | Does one seed give one training on this device? | yes | seed 1 twice: the same losses and weights; seed 2: different losses (2000 training tracks, 2 epochs) |

Checks 4 and 5 are unit tests (tests/test_learned_filter.py).

| | |
|---|---|
| Config | Phase 3: learning checks 1, 2, 3 and 6 on the real data |
| Model | Phase 3: KalmanNet-style GRU gain, K = K0 + dK |
| Seed | 1 |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Git commit | 3b51adb7900114c6e5afa421c22fa915bf8b49df |
| Created | 2026-12-03T08:47:09+00:00 |

![Check 2](figures/check2_learning_curve.png)

![Check 3](figures/check3_learning_curve.png)

![Check 3, error at every step](figures/check3_step_rmse.png)
