# Training run 2026-12-05_transformer_v2_30k_seed3

| | |
|---|---|
| Config | Phase 4: transformer gain on data v2, K = K0 + dK, 30,000 training tracks |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 169.7 m at epoch 43 of 63 |
| Training tracks, RMSE after the burn-in | 233.4 m before training (K0), 165.9 m with the kept weights |
| Memorization | 4.9 m: validation minus training RMSE +3.8 m with the kept weights, -1.1 m before training |
| Learning rate | 0.001 at the start, 1.6e-05 in the last epoch |
| Training time | 610.7 min |
| Checkpoint | checkpoints/2026-12-05_transformer_v2_30k_seed3/model.pt |
| Git commit | 11b2858ee365f323b5ffa7aecf6eb5f4a55ca636 |
| Created | 2026-12-05T09:52:03+00:00 |

![Learning curve](figures/training_curve.png)
