# Training run 2026-12-08_transformer_v2_30k_direct_seed3

| | |
|---|---|
| Config | Phase 5, ablation: transformer gain on data v2 without K0, K = dK, 30,000 training tracks |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 52223.5 m |
| Best validation RMSE | 169.2 m at epoch 57 of 67 |
| Training tracks, RMSE after the burn-in | 52457.4 m before training (K0), 165.6 m with the kept weights |
| Memorization | 237.4 m: validation minus training RMSE +3.5 m with the kept weights, -233.9 m before training |
| Learning rate | 0.001 at the start, 1e-05 in the last epoch |
| Training time | 627.0 min |
| Checkpoint | checkpoints/2026-12-08_transformer_v2_30k_direct_seed3/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-08T10:25:57+00:00 |

![Learning curve](figures/training_curve.png)
