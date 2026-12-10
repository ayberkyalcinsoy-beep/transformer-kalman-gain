# Training run 2026-12-09_gru_v2_rb_60k_seed1

| | |
|---|---|
| Config | Phase 7: KalmanNet-style GRU gain with range and bearing, K = K0(r) + dK, 60,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_60k: 60000 tracks; validation: 1000 tracks |
| Parameters | 118,408 |
| Validation RMSE before training (K0) | 220.0 m |
| Best validation RMSE | 138.7 m at epoch 30 of 50 |
| Training tracks, RMSE after the burn-in | 219.6 m before training (K0), 132.8 m with the kept weights |
| Memorization | 5.5 m: validation minus training RMSE +5.9 m with the kept weights, +0.4 m before training (K0) |
| Learning rate | 0.001 at the start, 6.3e-05 in the last epoch |
| Training time | 328.7 min |
| Checkpoint | checkpoints/2026-12-09_gru_v2_rb_60k_seed1/model.pt |
| Git commit | 66bd3c5dfe47e02bc6993a22653df32acdb4a757 |
| Created | 2026-12-09T11:59:58+00:00 |

![Learning curve](figures/training_curve.png)
