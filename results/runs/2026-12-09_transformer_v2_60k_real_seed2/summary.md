# Training run 2026-12-09_transformer_v2_60k_real_seed2

| | |
|---|---|
| Config | Phase 6: the 60,000-track transformer gain fine-tuned on the real training days (54 segments) |
| Seed | 2 (weights 2834126987, order 2358157858) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | real_train: 54 tracks; real_validation: 161 tracks |
| Parameters | 105,608 |
| Start | checkpoints/2026-12-07_transformer_v2_60k_seed2/model.pt |
| Validation RMSE of the start model | 159.1 m |
| Best validation RMSE | 149.9 m at epoch 2 of 12 |
| Training tracks, RMSE after the burn-in | 233.2 m of the start model, 200.7 m with the kept weights |
| Memorization | 23.3 m: validation minus training RMSE -50.8 m with the kept weights, -74.1 m of the start model |
| Learning rate | 0.0001 at the start, 5e-05 in the last epoch |
| Training time | 1.9 min |
| Checkpoint | checkpoints/2026-12-09_transformer_v2_60k_real_seed2/model.pt |
| Git commit | a38155493378babc66afd1ef70685f6bdb4762e3 |
| Created | 2026-12-09T06:49:40+00:00 |

![Learning curve](figures/training_curve.png)
