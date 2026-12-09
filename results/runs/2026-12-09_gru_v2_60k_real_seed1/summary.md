# Training run 2026-12-09_gru_v2_60k_real_seed1

| | |
|---|---|
| Config | Phase 6: the 60,000-track GRU gain fine-tuned on the real training days (54 segments) |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | real_train: 54 tracks; real_validation: 161 tracks |
| Parameters | 118,280 |
| Start | checkpoints/2026-12-06_gru_v2_60k_seed1/model.pt |
| Validation RMSE of the start model | 173.0 m |
| Best validation RMSE | 153.0 m at epoch 30 of 30 |
| Training tracks, RMSE after the burn-in | 358.4 m of the start model, 176.0 m with the kept weights |
| Memorization | 162.4 m: validation minus training RMSE -23.0 m with the kept weights, -185.4 m of the start model |
| Learning rate | 0.0001 at the start, 5e-05 in the last epoch |
| Training time | 1.2 min |
| Checkpoint | checkpoints/2026-12-09_gru_v2_60k_real_seed1/model.pt |
| Git commit | a38155493378babc66afd1ef70685f6bdb4762e3 |
| Created | 2026-12-09T06:49:40+00:00 |

![Learning curve](figures/training_curve.png)
