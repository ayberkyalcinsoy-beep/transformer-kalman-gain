# Training run 2026-12-03_gru_30k_seed3

| | |
|---|---|
| Config | Phase 3: KalmanNet-style GRU gain, K = K0 + dK, 30,000 training tracks |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 118,280 |
| Validation RMSE before training (K0) | 234.0 m |
| Best validation RMSE | 168.5 m at epoch 47 of 67 |
| Training tracks, RMSE after the burn-in | 233.5 m before training (K0), 163.3 m with the kept weights |
| Memorization | 4.6 m: validation minus training RMSE +5.1 m with the kept weights, +0.5 m before training |
| Learning rate | 0.001 at the start, 3.1e-05 in the last epoch |
| Training time | 122.3 min |
| Checkpoint | checkpoints/2026-12-03_gru_30k_seed3/model.pt |
| Git commit | 864fb7f36c37fe95e54cd01e569b27e40b0a41b7 |
| Created | 2026-12-03T19:57:27+00:00 |

![Learning curve](figures/training_curve.png)
