# Training run 2026-12-09_gru_v2_60k_real_seed2

| | |
|---|---|
| Config | Phase 6: the 60,000-track GRU gain fine-tuned on the real training days (54 segments) |
| Seed | 2 (weights 2834126987, order 2358157858) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | real_train: 54 tracks; real_validation: 161 tracks |
| Parameters | 118,280 |
| Start | checkpoints/2026-12-06_gru_v2_60k_seed2/model.pt |
| Validation RMSE of the start model | 175.8 m |
| Best validation RMSE | 154.8 m at epoch 19 of 19 |
| Training tracks, RMSE after the burn-in | 346.0 m of the start model, 181.6 m with the kept weights |
| Memorization | 143.4 m: validation minus training RMSE -26.8 m with the kept weights, -170.2 m of the start model |
| Learning rate | 0.0001 at the start, 5e-05 in the last epoch |
| Training time | 0.8 min |
| Checkpoint | checkpoints/2026-12-09_gru_v2_60k_real_seed2/model.pt |
| Git commit | a38155493378babc66afd1ef70685f6bdb4762e3 |
| Created | 2026-12-09T06:49:40+00:00 |

![Learning curve](figures/training_curve.png)
