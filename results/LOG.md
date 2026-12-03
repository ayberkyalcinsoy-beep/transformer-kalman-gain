# Results log

One line per experiment run: what was tried and what came out. The run folder holds the
configuration, the metrics with the git commit of the code, the tables and the figures.

| Date | Run | What was tried | Result |
|---|---|---|---|
| 2026-12-03 | [2026-12-03_tuning](runs/2026-12-03_tuning/summary.md) | Phase 2: q of the Kalman filter and the IMM settings, searched on validation | validation overall RMSE (m): KF best q = 11.6 m/s² 234; IMM, CV + CT (3 modes) 194, IMM, CV + CT (5 modes) 190 |
| 2026-12-03 | [2026-12-03_tuning_2](runs/2026-12-03_tuning_2/summary.md) | Phase 2: q of the Kalman filter and the IMM settings, searched on validation | validation overall RMSE (m): KF best q = 11.6 m/s² 234; IMM, CV + CT (3 modes) 194, IMM, CV + CT (5 modes) 190, IMM, CV + CT (7 modes) 188 |
| 2026-12-03 | [2026-12-03_baselines](runs/2026-12-03_baselines/summary.md) | Phase 2: classical methods with tuned settings, on validation and Test-E | validation overall RMSE (m): KF, low q 1485, KF, high q 260, KF, best q 234, IMM, 2 CV modes (proposal) 237, IMM, CV + CT (3 modes) 194, IMM, CV + CT (5 modes) 190, IMM, CV + CT (7 modes) 188; test_e overall RMSE (m): KF, low q 932, KF, high q 212, KF, best q 221, IMM, 2 CV modes (proposal) 190, IMM, CV + CT (3 modes) 171, IMM, CV + CT (5 modes) 170, IMM, CV + CT (7 modes) 165 |
| 2026-12-03 | [2026-12-03_baselines_2](runs/2026-12-03_baselines_2/summary.md) | Phase 2: classical methods with tuned settings, on validation and Test-E | validation overall RMSE (m): KF, low q 1485, KF, high q 260, KF, best q 234, IMM, 2 CV modes (proposal) 237, IMM, CV + CT (3 modes) 194, IMM, CV + CT (5 modes) 190, IMM, CV + CT (7 modes) 188; test_e overall RMSE (m): KF, low q 932, KF, high q 212, KF, best q 221, IMM, 2 CV modes (proposal) 190, IMM, CV + CT (3 modes) 171, IMM, CV + CT (5 modes) 170, IMM, CV + CT (7 modes) 165 |
