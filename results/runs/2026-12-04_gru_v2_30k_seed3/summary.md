# Training run 2026-12-04_gru_v2_30k_seed3

| | |
|---|---|
| Config | Phase 4: KalmanNet-style GRU gain on data v2, K = K0 + dK, 30,000 training tracks |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 118,280 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 167.8 m at epoch 47 of 61 |
| Training tracks, RMSE after the burn-in | 233.4 m before training (K0), 161.8 m with the kept weights |
| Memorization | 7.1 m: validation minus training RMSE +6.0 m with the kept weights, -1.1 m before training |
| Learning rate | 0.001 at the start, 6.3e-05 in the last epoch |
| Training time | 138.6 min |
| Checkpoint | checkpoints/2026-12-04_gru_v2_30k_seed3/model.pt |
| Git commit | 1fbce7d2df46d82124d87697ab6e58d8e6fa0e76 |
| Created | 2026-12-04T14:27:02+00:00 |

![Learning curve](figures/training_curve.png)
