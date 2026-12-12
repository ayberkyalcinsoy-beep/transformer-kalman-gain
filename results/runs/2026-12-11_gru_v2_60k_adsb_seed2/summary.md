# Training run 2026-12-11_gru_v2_60k_adsb_seed2

| | |
|---|---|
| Config | Phase 6 addendum: the 60,000-track GRU gain fine-tuned on the adsb.lol training days |
| Seed | 2 (weights 2834126987, order 2358157858) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | adsb_train: 7059 tracks; adsb_validation: 3311 tracks |
| Parameters | 118,280 |
| Start | checkpoints/2026-12-06_gru_v2_60k_seed2/model.pt |
| Validation RMSE of the start model | 248.0 m |
| Best validation RMSE | 144.1 m at epoch 15 of 25 |
| Training tracks, RMSE after the burn-in | 245.1 m of the start model, 141.3 m with the kept weights |
| Memorization | -0.1 m: validation minus training RMSE +2.8 m with the kept weights, +2.9 m of the start model |
| Learning rate | 0.0001 at the start, 2.5e-05 in the last epoch |
| Training time | 107.4 min |
| Checkpoint | checkpoints/2026-12-11_gru_v2_60k_adsb_seed2/model.pt |
| Git commit | e46216542033ac49423e4f3b6b03d9a170c41789 |
| Created | 2026-12-11T06:10:26+00:00 |

![Learning curve](figures/training_curve.png)
