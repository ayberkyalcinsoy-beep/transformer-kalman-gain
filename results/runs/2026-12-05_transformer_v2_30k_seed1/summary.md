# Training run 2026-12-05_transformer_v2_30k_seed1

| | |
|---|---|
| Config | Phase 4: transformer gain on data v2, K = K0 + dK, 30,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 169.3 m at epoch 59 of 71 |
| Training tracks, RMSE after the burn-in | 233.4 m before training (K0), 165.2 m with the kept weights |
| Memorization | 5.1 m: validation minus training RMSE +4.0 m with the kept weights, -1.1 m before training |
| Learning rate | 0.001 at the start, 1e-05 in the last epoch |
| Training time | 656.2 min |
| Checkpoint | checkpoints/2026-12-05_transformer_v2_30k_seed1/model.pt |
| Git commit | 11b2858ee365f323b5ffa7aecf6eb5f4a55ca636 |
| Created | 2026-12-05T09:51:58+00:00 |

![Learning curve](figures/training_curve.png)
