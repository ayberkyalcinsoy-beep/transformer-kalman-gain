# Training run 2026-12-05_transformer_v2_30k_seed2

| | |
|---|---|
| Config | Phase 4: transformer gain on data v2, K = K0 + dK, 30,000 training tracks |
| Seed | 2 (weights 2834126987, order 2358157858) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 168.2 m at epoch 59 of 75 |
| Training tracks, RMSE after the burn-in | 233.4 m before training (K0), 164.4 m with the kept weights |
| Memorization | 4.9 m: validation minus training RMSE +3.8 m with the kept weights, -1.1 m before training |
| Learning rate | 0.001 at the start, 1.6e-05 in the last epoch |
| Training time | 682.1 min |
| Checkpoint | checkpoints/2026-12-05_transformer_v2_30k_seed2/model.pt |
| Git commit | 11b2858ee365f323b5ffa7aecf6eb5f4a55ca636 |
| Created | 2026-12-05T09:52:02+00:00 |

![Learning curve](figures/training_curve.png)
