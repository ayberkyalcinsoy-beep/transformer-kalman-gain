# Training run 2026-12-11_transformer_v2_60k_adsb_seed1

| | |
|---|---|
| Config | Phase 6 addendum: the 60,000-track transformer gain fine-tuned on the adsb.lol training days |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | adsb_train: 7059 tracks; adsb_validation: 3311 tracks |
| Parameters | 105,608 |
| Start | checkpoints/2026-12-07_transformer_v2_60k_seed1/model.pt |
| Validation RMSE of the start model | 193.5 m |
| Best validation RMSE | 144.5 m at epoch 17 of 20 |
| Training tracks, RMSE after the burn-in | 191.8 m of the start model, 142.0 m with the kept weights |
| Memorization | 0.9 m: validation minus training RMSE +2.5 m with the kept weights, +1.7 m of the start model |
| Learning rate | 0.0001 at the start, 5e-05 in the last epoch |
| Training time | 325.4 min |
| Checkpoint | checkpoints/2026-12-11_transformer_v2_60k_adsb_seed1/model.pt |
| Git commit | e46216542033ac49423e4f3b6b03d9a170c41789 |
| Created | 2026-12-11T06:10:29+00:00 |

![Learning curve](figures/training_curve.png)
