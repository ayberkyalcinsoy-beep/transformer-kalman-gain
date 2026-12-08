# Training run 2026-12-06_gru_v2_10k_seed1

| | |
|---|---|
| Config | Phase 5, RQ3: KalmanNet-style GRU gain on data v2, K = K0 + dK, 10,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 10000 tracks; validation: 1000 tracks |
| Parameters | 118,280 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 173.6 m at epoch 40 of 60 |
| Training tracks, RMSE after the burn-in | 233.5 m before training (K0), 166.8 m with the kept weights |
| Memorization | 8.0 m: validation minus training RMSE +6.8 m with the kept weights, -1.2 m before training |
| Learning rate | 0.001 at the start, 3.1e-05 in the last epoch |
| Training time | 37.7 min |
| Checkpoint | checkpoints/2026-12-06_gru_v2_10k_seed1/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-06T00:21:54+00:00 |

![Learning curve](figures/training_curve.png)
