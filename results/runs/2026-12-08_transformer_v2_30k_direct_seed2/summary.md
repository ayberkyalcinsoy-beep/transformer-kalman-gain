# Training run 2026-12-08_transformer_v2_30k_direct_seed2

| | |
|---|---|
| Config | Phase 5, ablation: transformer gain on data v2 without K0, K = dK, 30,000 training tracks |
| Seed | 2 (weights 2834126987, order 2358157858) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 52223.5 m |
| Best validation RMSE | 168.6 m at epoch 66 of 86 |
| Training tracks, RMSE after the burn-in | 52457.4 m before training (K0), 164.3 m with the kept weights |
| Memorization | 238.1 m: validation minus training RMSE +4.2 m with the kept weights, -233.9 m before training |
| Learning rate | 0.001 at the start, 1e-05 in the last epoch |
| Training time | 823.3 min |
| Checkpoint | checkpoints/2026-12-08_transformer_v2_30k_direct_seed2/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-08T06:26:09+00:00 |

![Learning curve](figures/training_curve.png)
