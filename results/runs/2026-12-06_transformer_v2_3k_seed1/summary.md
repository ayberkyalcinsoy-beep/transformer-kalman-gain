# Training run 2026-12-06_transformer_v2_3k_seed1

| | |
|---|---|
| Config | Phase 5, RQ3: transformer gain on data v2, K = K0 + dK, 3,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 3000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 180.1 m at epoch 46 of 54 |
| Training tracks, RMSE after the burn-in | 233.3 m before training (K0), 169.5 m with the kept weights |
| Memorization | 11.6 m: validation minus training RMSE +10.6 m with the kept weights, -1.0 m before training |
| Learning rate | 0.001 at the start, 6.3e-05 in the last epoch |
| Training time | 52.6 min |
| Checkpoint | checkpoints/2026-12-06_transformer_v2_3k_seed1/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-06T08:41:04+00:00 |

![Learning curve](figures/training_curve.png)
