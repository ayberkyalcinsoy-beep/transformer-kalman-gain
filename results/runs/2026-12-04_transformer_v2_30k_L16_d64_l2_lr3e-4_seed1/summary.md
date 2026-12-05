# Training run 2026-12-04_transformer_v2_30k_L16_d64_l2_lr3e-4_seed1

| | |
|---|---|
| Config | Phase 4: transformer gain on data v2, K = K0 + dK, 30,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 105,608 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 172.1 m at epoch 82 of 82 |
| Training tracks, RMSE after the burn-in | 233.4 m before training (K0), 169.1 m with the kept weights |
| Memorization | 4.1 m: validation minus training RMSE +3.0 m with the kept weights, -1.1 m before training |
| Learning rate | 0.0003 at the start, 1e-05 in the last epoch |
| Training time | 934.5 min |
| Checkpoint | checkpoints/2026-12-04_transformer_v2_30k_L16_d64_l2_lr3e-4_seed1/model.pt |
| Git commit | adb648d81c78478931e75578e06943ce6f80547d |
| Created | 2026-12-04T18:10:03+00:00 |

![Learning curve](figures/training_curve.png)
