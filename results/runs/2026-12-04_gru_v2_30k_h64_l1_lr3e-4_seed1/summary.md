# Training run 2026-12-04_gru_v2_30k_h64_l1_lr3e-4_seed1

| | |
|---|---|
| Config | Phase 4: KalmanNet-style GRU gain on data v2, K = K0 + dK, 30,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 30,472 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 173.4 m at epoch 82 of 89 |
| Training tracks, RMSE after the burn-in | 233.4 m before training (K0), 172.1 m with the kept weights |
| Memorization | 2.4 m: validation minus training RMSE +1.3 m with the kept weights, -1.1 m before training |
| Learning rate | 0.0003 at the start, 1e-05 in the last epoch |
| Training time | 112.4 min |
| Checkpoint | checkpoints/2026-12-04_gru_v2_30k_h64_l1_lr3e-4_seed1/model.pt |
| Git commit | f407484cbe00e2c672db6638fbda926b7e639423 |
| Created | 2026-12-04T12:27:23+00:00 |

![Learning curve](figures/training_curve.png)
