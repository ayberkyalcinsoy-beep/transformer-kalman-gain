# Training run 2026-12-11_gru_v2_60k_adsb_seed1

| | |
|---|---|
| Config | Phase 6 addendum: the 60,000-track GRU gain fine-tuned on the adsb.lol training days |
| Seed | 1 (weights 1835504127, order 1731038949) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | adsb_train: 7059 tracks; adsb_validation: 3311 tracks |
| Parameters | 118,280 |
| Start | checkpoints/2026-12-06_gru_v2_60k_seed1/model.pt |
| Validation RMSE of the start model | 249.3 m |
| Best validation RMSE | 144.3 m at epoch 19 of 20 |
| Training tracks, RMSE after the burn-in | 247.9 m of the start model, 141.0 m with the kept weights |
| Memorization | 1.9 m: validation minus training RMSE +3.3 m with the kept weights, +1.4 m of the start model |
| Learning rate | 0.0001 at the start, 5e-05 in the last epoch |
| Training time | 91.9 min |
| Checkpoint | checkpoints/2026-12-11_gru_v2_60k_adsb_seed1/model.pt |
| Git commit | e46216542033ac49423e4f3b6b03d9a170c41789 |
| Created | 2026-12-11T06:10:25+00:00 |

![Learning curve](figures/training_curve.png)
