# Training run 2026-12-08_transformer_v2_30k_direct_seed1

| | |
|---|---|
| Config | Phase 5, ablation: transformer gain on data v2 without K0, K = dK, 30,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 52223.5 m |
| Best validation RMSE | 169.1 m at epoch 75 of 83 |
| Training tracks, RMSE after the burn-in | 52457.4 m before training (K0), 164.2 m with the kept weights |
| Memorization | 238.8 m: validation minus training RMSE +4.9 m with the kept weights, -233.9 m before training |
| Learning rate | 0.001 at the start, 1e-05 in the last epoch |
| Training time | 736.1 min |
| Checkpoint | checkpoints/2026-12-08_transformer_v2_30k_direct_seed1/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-08T09:35:28+00:00 |

![Learning curve](figures/training_curve.png)
