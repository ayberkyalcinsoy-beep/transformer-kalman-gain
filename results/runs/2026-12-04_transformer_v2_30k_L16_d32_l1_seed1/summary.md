# Training run 2026-12-04_transformer_v2_30k_L16_d32_l1_seed1

| | |
|---|---|
| Config | Phase 4: transformer gain on data v2, K = K0 + dK, 30,000 training tracks |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_30k: 30000 tracks; validation: 1000 tracks |
| Parameters | 14,504 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 175.7 m at epoch 94 of 104 |
| Training tracks, RMSE after the burn-in | 233.4 m before training (K0), 174.2 m with the kept weights |
| Memorization | 2.6 m: validation minus training RMSE +1.5 m with the kept weights, -1.1 m before training |
| Learning rate | 0.001 at the start, 1e-05 in the last epoch |
| Training time | 417.8 min |
| Checkpoint | checkpoints/2026-12-04_transformer_v2_30k_L16_d32_l1_seed1/model.pt |
| Git commit | adb648d81c78478931e75578e06943ce6f80547d |
| Created | 2026-12-04T18:10:03+00:00 |

![Learning curve](figures/training_curve.png)
