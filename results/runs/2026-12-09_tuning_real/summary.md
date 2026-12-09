# Run 2026-12-09_tuning_real

- Config: Phase 6: q of the Kalman filter and the 7-mode IMM, searched on the real validation days
- Git commit: a38155493378babc66afd1ef70685f6bdb4762e3
- Set: real_validation, 161 tracks; objective: overall position RMSE
- Settings evaluated: 293

## Kalman filter

Best acceleration std 3.06 m/s² with RMSE (m): overall 180.4, straight 164.2, turn 236.1, post_turn 188.0

## IMM

### IMM, CV + CT (7 modes)

| Start | Sweeps | New settings | Overall RMSE (m) |
|---|---|---|---|
| 1 | 4 | 102 | 147.4 |
| 2 | 4 | 77 | 147.4 |
| 3 | 5 | 83 | 147.4 |

Best setting:

- cv_accel_std_mps2: 0.002 (edge of the grid)
- ct_accel_std_mps2: 0.5 (edge of the grid)
- turn_rate_1_dps: 0.5 (edge of the grid)
- turn_rate_2_dps: 1.0
- turn_rate_3_dps: 2.5
- straight_sojourn_s: 160.0 (edge of the grid)
- turn_sojourn_s: 20.0
- turn_exit: uniform

RMSE (m): overall 147.4, straight 133.8, turn 183.8, post_turn 172.3

Selected: IMM, CV + CT (7 modes).
