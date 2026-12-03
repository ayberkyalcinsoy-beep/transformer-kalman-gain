# Run 2026-12-03_tuning_2

- Config: Phase 2: q of the Kalman filter and the IMM settings, searched on validation
- Git commit: e6885e48c32aed0045d31ad96f0410e9517aa942
- Set: validation, 1000 tracks; objective: overall position RMSE
- Settings evaluated: 684

## Kalman filter

Best acceleration std 11.6 m/s² with RMSE (m): overall 234.0, straight 215.9, turn 254.8, post_turn 227.0

## IMM

### IMM, CV + CT (3 modes)

| Start | Sweeps | New settings | Overall RMSE (m) |
|---|---|---|---|
| 1 | 3 | 69 | 193.5 |
| 2 | 4 | 67 | 193.5 |
| 3 | 3 | 53 | 193.5 |

Best setting:

- cv_accel_std_mps2: 0.002 (edge of the grid)
- ct_accel_std_mps2: 2.0
- turn_rate_1_dps: 4.0
- straight_sojourn_s: 80.0
- turn_sojourn_s: 20.0
- turn_exit: to_straight

RMSE (m): overall 193.5, straight 161.4, turn 215.9, post_turn 199.4

### IMM, CV + CT (5 modes)

| Start | Sweeps | New settings | Overall RMSE (m) |
|---|---|---|---|
| 1 | 3 | 90 | 189.9 |
| 2 | 4 | 54 | 189.9 |
| 3 | 4 | 81 | 189.9 |

Best setting:

- cv_accel_std_mps2: 0.002 (edge of the grid)
- ct_accel_std_mps2: 1.0
- turn_rate_1_dps: 2.5
- turn_rate_2_dps: 4.5
- straight_sojourn_s: 80.0
- turn_sojourn_s: 20.0
- turn_exit: to_straight

RMSE (m): overall 189.9, straight 159.5, turn 212.1, post_turn 194.3

### IMM, CV + CT (7 modes)

| Start | Sweeps | New settings | Overall RMSE (m) |
|---|---|---|---|
| 1 | 3 | 72 | 188.0 |
| 2 | 4 | 53 | 188.0 |
| 3 | 5 | 114 | 188.0 |

Best setting:

- cv_accel_std_mps2: 0.002 (edge of the grid)
- ct_accel_std_mps2: 1.0
- turn_rate_1_dps: 2.0
- turn_rate_2_dps: 3.5
- turn_rate_3_dps: 4.5
- straight_sojourn_s: 80.0
- turn_sojourn_s: 40.0
- turn_exit: to_straight

RMSE (m): overall 188.0, straight 157.4, turn 206.9, post_turn 197.2

Selected: IMM, CV + CT (7 modes).
