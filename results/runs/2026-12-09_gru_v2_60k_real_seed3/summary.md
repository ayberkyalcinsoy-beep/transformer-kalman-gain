# Training run 2026-12-09_gru_v2_60k_real_seed3

| | |
|---|---|
| Config | Phase 6: the 60,000-track GRU gain fine-tuned on the real training days (54 segments) |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | real_train: 54 tracks; real_validation: 161 tracks |
| Parameters | 118,280 |
| Start | checkpoints/2026-12-06_gru_v2_60k_seed3/model.pt |
| Validation RMSE of the start model | 176.6 m |
| Best validation RMSE | 150.7 m at epoch 27 of 30 |
| Training tracks, RMSE after the burn-in | 330.5 m of the start model, 169.5 m with the kept weights |
| Memorization | 135.1 m: validation minus training RMSE -18.8 m with the kept weights, -153.9 m of the start model |
| Learning rate | 0.0001 at the start, 0.0001 in the last epoch |
| Training time | 1.2 min |
| Checkpoint | checkpoints/2026-12-09_gru_v2_60k_real_seed3/model.pt |
| Git commit | a38155493378babc66afd1ef70685f6bdb4762e3 |
| Created | 2026-12-09T06:49:40+00:00 |

![Learning curve](figures/training_curve.png)
