# Training run 2026-12-04_gru_v2_30k_h128_l2_seed1

| | |
|---|---|
| Config | Phase 4: KalmanNet-style GRU gain on data v2, K = K0 + dK, 30,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 217,352 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 169.0 m at epoch 26 of 46 |
| Training tracks, RMSE after the burn-in | 233.4 m before training (K0), 164.4 m with the kept weights |
| Memorization | 5.7 m: validation minus training RMSE +4.6 m with the kept weights, -1.1 m before training |
| Learning rate | 0.001 at the start, 0.00013 in the last epoch |
| Training time | 131.1 min |
| Checkpoint | checkpoints/2026-12-04_gru_v2_30k_h128_l2_seed1/model.pt |
| Git commit | f407484cbe00e2c672db6638fbda926b7e639423 |
| Created | 2026-12-04T10:15:44+00:00 |

![Learning curve](figures/training_curve.png)
