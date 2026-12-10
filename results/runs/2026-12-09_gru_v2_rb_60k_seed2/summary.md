# Training run 2026-12-09_gru_v2_rb_60k_seed2

| | |
|---|---|
| Config | Phase 7: KalmanNet-style GRU gain with range and bearing, K = K0(r) + dK, 60,000 training tracks |
| Seed | 2 (weights 2834126987, order 2358157858) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_60k: 60000 tracks; validation: 1000 tracks |
| Parameters | 118,408 |
| Validation RMSE before training (K0) | 220.0 m |
| Best validation RMSE | 138.4 m at epoch 29 of 49 |
| Training tracks, RMSE after the burn-in | 219.6 m before training (K0), 133.3 m with the kept weights |
| Memorization | 4.8 m: validation minus training RMSE +5.2 m with the kept weights, +0.4 m before training (K0) |
| Learning rate | 0.001 at the start, 3.1e-05 in the last epoch |
| Training time | 295.3 min |
| Checkpoint | checkpoints/2026-12-09_gru_v2_rb_60k_seed2/model.pt |
| Git commit | 66bd3c5dfe47e02bc6993a22653df32acdb4a757 |
| Created | 2026-12-09T17:29:46+00:00 |

![Learning curve](figures/training_curve.png)
