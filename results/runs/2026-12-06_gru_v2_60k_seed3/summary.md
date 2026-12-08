# Training run 2026-12-06_gru_v2_60k_seed3

| | |
|---|---|
| Config | Phase 5, RQ3: KalmanNet-style GRU gain on data v2, K = K0 + dK, 60,000 training tracks |
| Seed | 3 (weights 1576890651, order 2902887791) |
| Device | cpu, 3 CPU threads (torch 2.15.0+cu132) |
| Data | train_60k: 60000 tracks; validation: 1000 tracks |
| Parameters | 118,280 |
| Validation RMSE before training (K0) | 232.3 m |
| Best validation RMSE | 165.7 m at epoch 50 of 70 |
| Training tracks, RMSE after the burn-in | 233.3 m before training (K0), 161.6 m with the kept weights |
| Memorization | 5.1 m: validation minus training RMSE +4.1 m with the kept weights, -1.0 m before training |
| Learning rate | 0.001 at the start, 1e-05 in the last epoch |
| Training time | 243.6 min |
| Checkpoint | checkpoints/2026-12-06_gru_v2_60k_seed3/model.pt |
| Git commit | 491e68ac6bc970dc80bb2f641e4c8429d51ce86d |
| Created | 2026-12-06T08:59:50+00:00 |

![Learning curve](figures/training_curve.png)
