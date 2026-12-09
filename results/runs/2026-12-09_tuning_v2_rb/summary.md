# Run 2026-12-09_tuning_v2_rb

- Config: Phase 7: q of the EKF and the EKF-based 7-mode IMM, searched on validation of data v2_rb
- Git commit: 53c1be9ec56a630bf3df3bdb8c4b0c56a1d99255
- Set: validation, 1000 tracks; objective: overall position RMSE
- Settings evaluated: 204

## Kalman filter

Best acceleration std 11.6 m/s² with RMSE (m): overall 219.5, straight 200.2, turn 244.2, post_turn 211.4

## IMM

### IMM, CV + CT (7 modes)

| Start | Sweeps | New settings | Overall RMSE (m) |
|---|---|---|---|
| 1 | 3 | 93 | 154.7 |
| 2 | 2 | 23 | 154.7 |
| 3 | 3 | 57 | 154.7 |

Best setting:

- cv_accel_std_mps2: 0.002 (edge of the grid)
- ct_accel_std_mps2: 0.5 (edge of the grid)
- turn_rate_1_dps: 1.5
- turn_rate_2_dps: 3.0
- turn_rate_3_dps: 4.5
- straight_sojourn_s: 160.0 (edge of the grid)
- turn_sojourn_s: 40.0
- turn_exit: uniform

RMSE (m): overall 154.7, straight 124.4, turn 172.9, post_turn 170.7

Selected: IMM, CV + CT (7 modes).
