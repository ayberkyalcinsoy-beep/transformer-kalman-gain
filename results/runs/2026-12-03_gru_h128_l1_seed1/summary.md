# Training run 2026-12-03_gru_h128_l1_seed1

| | |
|---|---|
| Config | Phase 3: KalmanNet-style GRU gain, K = K0 + dK |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train: 10000 tracks; validation: 1000 tracks |
| Parameters | 118,280 |
| Validation RMSE before training (K0) | 234.0 m |
| Best validation RMSE | 174.2 m at epoch 49 of 69 |
| Learning rate | 0.001 at the start, 1e-05 in the last epoch |
| Training time | 38.4 min |
| Checkpoint | checkpoints/2026-12-03_gru_h128_l1_seed1/model.pt |
| Git commit | 33b2b41c5d2f73c57eb7ce84fc020208511dd9ba |
| Created | 2026-12-03T09:08:22+00:00 |

![Learning curve](figures/training_curve.png)
