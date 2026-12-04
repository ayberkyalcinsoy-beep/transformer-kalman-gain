# Training run 2026-12-03_gru_30k_seed2

| | |
|---|---|
| Config | Phase 3: KalmanNet-style GRU gain, K = K0 + dK, 30,000 training tracks |
| Seed | 2 (weights 2834126987, order 2358157858) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 118,280 |
| Validation RMSE before training (K0) | 234.0 m |
| Best validation RMSE | 168.5 m at epoch 54 of 74 |
| Training tracks, RMSE after the burn-in | 233.5 m before training (K0), 163.3 m with the kept weights |
| Memorization | 4.7 m: validation minus training RMSE +5.2 m with the kept weights, +0.5 m before training |
| Learning rate | 0.001 at the start, 1e-05 in the last epoch |
| Training time | 131.4 min |
| Checkpoint | checkpoints/2026-12-03_gru_30k_seed2/model.pt |
| Git commit | 864fb7f36c37fe95e54cd01e569b27e40b0a41b7 |
| Created | 2026-12-03T19:57:27+00:00 |

![Learning curve](figures/training_curve.png)
