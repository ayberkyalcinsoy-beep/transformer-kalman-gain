# Training run 2026-12-06_gru_v2_60k_seed2

| | |
|---|---|
| Config | Phase 5, RQ3: KalmanNet-style GRU gain on data v2, K = K0 + dK, 60,000 training tracks |
| Seed | 2 (weights 2834126987, order 2358157858) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_60k: 60000 tracks; validation: 1000 tracks |
| Parameters | 118,280 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 165.4 m at epoch 44 of 64 |
| Training tracks, RMSE after the burn-in | 233.3 m before training (K0), 161.8 m with the kept weights |
| Memorization | 4.6 m: validation minus training RMSE +3.6 m with the kept weights, -1.0 m before training |
| Learning rate | 0.001 at the start, 1.6e-05 in the last epoch |
| Training time | 221.2 min |
| Checkpoint | checkpoints/2026-12-06_gru_v2_60k_seed2/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-06T05:17:40+00:00 |

![Learning curve](figures/training_curve.png)
