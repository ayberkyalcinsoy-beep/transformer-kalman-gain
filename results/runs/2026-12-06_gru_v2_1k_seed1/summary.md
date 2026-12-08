# Training run 2026-12-06_gru_v2_1k_seed1

| | |
|---|---|
| Config | Phase 5, RQ3: KalmanNet-style GRU gain on data v2, K = K0 + dK, 1,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 1000 tracks; validation: 1000 tracks |
| Parameters | 118,280 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 184.7 m at epoch 45 of 65 |
| Training tracks, RMSE after the burn-in | 233.7 m before training (K0), 174.5 m with the kept weights |
| Memorization | 11.6 m: validation minus training RMSE +10.2 m with the kept weights, -1.4 m before training |
| Learning rate | 0.001 at the start, 1.6e-05 in the last epoch |
| Training time | 4.5 min |
| Checkpoint | checkpoints/2026-12-06_gru_v2_1k_seed1/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-05T23:32:35+00:00 |

![Learning curve](figures/training_curve.png)
