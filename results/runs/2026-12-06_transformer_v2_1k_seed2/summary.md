# Training run 2026-12-06_transformer_v2_1k_seed2

| | |
|---|---|
| Config | Phase 5, RQ3: transformer gain on data v2, K = K0 + dK, 1,000 training tracks |
| Seed | 2 (weights 2834126987, order 2358157858) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 1000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 187.0 m at epoch 34 of 54 |
| Training tracks, RMSE after the burn-in | 233.7 m before training (K0), 178.6 m with the kept weights |
| Memorization | 9.8 m: validation minus training RMSE +8.4 m with the kept weights, -1.4 m before training |
| Learning rate | 0.001 at the start, 6.3e-05 in the last epoch |
| Training time | 19.0 min |
| Checkpoint | checkpoints/2026-12-06_transformer_v2_1k_seed2/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-06T11:44:52+00:00 |

![Learning curve](figures/training_curve.png)
