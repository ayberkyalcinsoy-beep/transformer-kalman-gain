# Training run 2026-12-10_gru_v2_rb_60k_seed3

| | |
|---|---|
| Config | Phase 7: KalmanNet-style GRU gain with range and bearing, K = K0(r) + dK, 60,000 training tracks |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_60k: 60000 tracks; validation: 1000 tracks |
| Parameters | 118,408 |
| Validation RMSE before training (K0) | 220.0 m |
| Best validation RMSE | 138.0 m at epoch 33 of 53 |
| Training tracks, RMSE after the burn-in | 219.6 m before training (K0), 132.6 m with the kept weights |
| Memorization | 5.1 m: validation minus training RMSE +5.5 m with the kept weights, +0.4 m before training (K0) |
| Learning rate | 0.001 at the start, 6.3e-05 in the last epoch |
| Training time | 317.6 min |
| Checkpoint | checkpoints/2026-12-10_gru_v2_rb_60k_seed3/model.pt |
| Git commit | 66bd3c5dfe47e02bc6993a22653df32acdb4a757 |
| Created | 2026-12-09T22:26:07+00:00 |

![Learning curve](figures/training_curve.png)
