# Training run 2026-12-11_gru_v2_60k_adsb_seed3

| | |
|---|---|
| Config | Phase 6 addendum: the 60,000-track GRU gain fine-tuned on the adsb.lol training days |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | adsb_train: 7059 tracks; adsb_validation: 3311 tracks |
| Parameters | 118,280 |
| Start | checkpoints/2026-12-06_gru_v2_60k_seed3/model.pt |
| Validation RMSE of the start model | 255.3 m |
| Best validation RMSE | 144.2 m at epoch 16 of 23 |
| Training tracks, RMSE after the burn-in | 250.8 m of the start model, 141.6 m with the kept weights |
| Memorization | -1.8 m: validation minus training RMSE +2.7 m with the kept weights, +4.5 m of the start model |
| Learning rate | 0.0001 at the start, 5e-05 in the last epoch |
| Training time | 100.3 min |
| Checkpoint | checkpoints/2026-12-11_gru_v2_60k_adsb_seed3/model.pt |
| Git commit | e46216542033ac49423e4f3b6b03d9a170c41789 |
| Created | 2026-12-11T06:10:27+00:00 |

![Learning curve](figures/training_curve.png)
