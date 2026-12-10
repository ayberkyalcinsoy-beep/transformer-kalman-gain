# Training run 2026-12-09_transformer_v2_rb_60k_seed3

| | |
|---|---|
| Config | Phase 7: transformer gain with range and bearing, K = K0(r) + dK, 60,000 training tracks |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_60k: 60000 tracks; validation: 1000 tracks |
| Parameters | 105,672 |
| Validation RMSE before training (K0) | 220.0 m |
| Best validation RMSE | 140.4 m at epoch 52 of 70 |
| Training tracks, RMSE after the burn-in | 219.6 m before training (K0), 136.0 m with the kept weights |
| Memorization | 4.0 m: validation minus training RMSE +4.4 m with the kept weights, +0.4 m before training (K0) |
| Learning rate | 0.001 at the start, 1e-05 in the last epoch |
| Training time | 2029.0 min |
| Checkpoint | checkpoints/2026-12-09_transformer_v2_rb_60k_seed3/model.pt |
| Git commit | 66bd3c5dfe47e02bc6993a22653df32acdb4a757 |
| Created | 2026-12-09T11:55:04+00:00 |

![Learning curve](figures/training_curve.png)
