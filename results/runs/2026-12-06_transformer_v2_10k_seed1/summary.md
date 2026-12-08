# Training run 2026-12-06_transformer_v2_10k_seed1

| | |
|---|---|
| Config | Phase 5, RQ3: transformer gain on data v2, K = K0 + dK, 10,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 10000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 173.6 m at epoch 47 of 54 |
| Training tracks, RMSE after the burn-in | 233.5 m before training (K0), 167.3 m with the kept weights |
| Memorization | 7.5 m: validation minus training RMSE +6.3 m with the kept weights, -1.2 m before training |
| Learning rate | 0.001 at the start, 3.1e-05 in the last epoch |
| Training time | 167.2 min |
| Checkpoint | checkpoints/2026-12-06_transformer_v2_10k_seed1/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-05T23:19:20+00:00 |

![Learning curve](figures/training_curve.png)
