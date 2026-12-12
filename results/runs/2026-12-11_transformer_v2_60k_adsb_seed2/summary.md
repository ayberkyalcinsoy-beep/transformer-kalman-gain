# Training run 2026-12-11_transformer_v2_60k_adsb_seed2

| | |
|---|---|
| Config | Phase 6 addendum: the 60,000-track transformer gain fine-tuned on the adsb.lol training days |
| Seed | 2 (weights 2834126987, order 2358157858) |
| Device | cuda, 1 CPU threads (torch 2.15.0+cu132) |
| Data | adsb_train: 7059 tracks; adsb_validation: 3311 tracks |
| Parameters | 105,608 |
| Start | checkpoints/2026-12-07_transformer_v2_60k_seed2/model.pt |
| Validation RMSE of the start model | 192.6 m |
| Best validation RMSE | 144.2 m at epoch 16 of 24 |
| Training tracks, RMSE after the burn-in | 192.0 m of the start model, 141.9 m with the kept weights |
| Memorization | 1.7 m: validation minus training RMSE +2.3 m with the kept weights, +0.6 m of the start model |
| Learning rate | 0.0001 at the start, 2.5e-05 in the last epoch |
| Training time | 389.8 min |
| Checkpoint | checkpoints/2026-12-11_transformer_v2_60k_adsb_seed2/model.pt |
| Git commit | e46216542033ac49423e4f3b6b03d9a170c41789 |
| Created | 2026-12-11T06:10:31+00:00 |

![Learning curve](figures/training_curve.png)
