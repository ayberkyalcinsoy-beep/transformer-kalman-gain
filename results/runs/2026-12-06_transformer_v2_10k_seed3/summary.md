# Training run 2026-12-06_transformer_v2_10k_seed3

| | |
|---|---|
| Config | Phase 5, RQ3: transformer gain on data v2, K = K0 + dK, 10,000 training tracks |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 10000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 173.8 m at epoch 37 of 57 |
| Training tracks, RMSE after the burn-in | 233.5 m before training (K0), 168.6 m with the kept weights |
| Memorization | 6.3 m: validation minus training RMSE +5.2 m with the kept weights, -1.2 m before training |
| Learning rate | 0.001 at the start, 3.1e-05 in the last epoch |
| Training time | 186.9 min |
| Checkpoint | checkpoints/2026-12-06_transformer_v2_10k_seed3/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-06T05:33:31+00:00 |

![Learning curve](figures/training_curve.png)
