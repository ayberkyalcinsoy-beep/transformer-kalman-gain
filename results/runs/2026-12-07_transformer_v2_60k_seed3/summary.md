# Training run 2026-12-07_transformer_v2_60k_seed3

| | |
|---|---|
| Config | Phase 5, RQ3: transformer gain on data v2, K = K0 + dK, 60,000 training tracks |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_60k: 60000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 166.6 m at epoch 59 of 79 |
| Training tracks, RMSE after the burn-in | 233.3 m before training (K0), 163.5 m with the kept weights |
| Memorization | 4.1 m: validation minus training RMSE +3.1 m with the kept weights, -1.0 m before training |
| Learning rate | 0.001 at the start, 1e-05 in the last epoch |
| Training time | 1569.2 min |
| Checkpoint | checkpoints/2026-12-07_transformer_v2_60k_seed3/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-07T08:12:54+00:00 |

![Learning curve](figures/training_curve.png)
