# Training run 2026-12-04_gru_v2_30k_seed1

| | |
|---|---|
| Config | Phase 4: KalmanNet-style GRU gain on data v2, K = K0 + dK, 30,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 118,280 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 167.4 m at epoch 46 of 65 |
| Training tracks, RMSE after the burn-in | 233.4 m before training (K0), 161.9 m with the kept weights |
| Memorization | 6.5 m: validation minus training RMSE +5.4 m with the kept weights, -1.1 m before training |
| Learning rate | 0.001 at the start, 1.6e-05 in the last epoch |
| Training time | 143.5 min |
| Checkpoint | checkpoints/2026-12-04_gru_v2_30k_seed1/model.pt |
| Git commit | 1fbce7d2df46d82124d87697ab6e58d8e6fa0e76 |
| Created | 2026-12-04T14:27:02+00:00 |

![Learning curve](figures/training_curve.png)
