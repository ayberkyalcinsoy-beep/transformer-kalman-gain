# Training run 2026-12-06_transformer_v2_3k_seed3

| | |
|---|---|
| Config | Phase 5, RQ3: transformer gain on data v2, K = K0 + dK, 3,000 training tracks |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 3000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 179.4 m at epoch 32 of 52 |
| Training tracks, RMSE after the burn-in | 233.3 m before training (K0), 172.1 m with the kept weights |
| Memorization | 8.3 m: validation minus training RMSE +7.3 m with the kept weights, -1.0 m before training |
| Learning rate | 0.001 at the start, 3.1e-05 in the last epoch |
| Training time | 50.9 min |
| Checkpoint | checkpoints/2026-12-06_transformer_v2_3k_seed3/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-06T10:35:56+00:00 |

![Learning curve](figures/training_curve.png)
