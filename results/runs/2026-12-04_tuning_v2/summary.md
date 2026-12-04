# Run 2026-12-04_tuning_v2

- Config: Phase 4: q of the Kalman filter and the IMM settings, searched on validation of data v2
- Git commit: d8e689ef30de2bb48b7e918b9f72624a69add604
- Set: validation, 1000 tracks; objective: overall position RMSE
- Settings evaluated: 811

## Kalman filter

Best acceleration std 11.6 m/s² with RMSE (m): overall 232.3, straight 214.9, turn 254.9, post_turn 225.1

## IMM

### IMM, CV + CT (3 modes)

| Start | Sweeps | New settings | Overall RMSE (m) |
|---|---|---|---|
| 1 | 3 | 85 | 189.2 |
| 2 | 3 | 67 | 189.5 |
| 3 | 5 | 105 | 189.2 |

Best setting:

- cv_accel_std_mps2: 0.002 (edge of the grid)
- ct_accel_std_mps2: 3.0
- turn_rate_1_dps: 4.0
- straight_sojourn_s: 80.0
- turn_sojourn_s: 20.0
- turn_exit: to_straight

RMSE (m): overall 189.2, straight 154.7, turn 217.3, post_turn 196.4

### IMM, CV + CT (5 modes)

| Start | Sweeps | New settings | Overall RMSE (m) |
|---|---|---|---|
| 1 | 5 | 136 | 183.1 |
| 2 | 3 | 74 | 184.4 |
| 3 | 5 | 62 | 183.1 |

Best setting:

- cv_accel_std_mps2: 0.002 (edge of the grid)
- ct_accel_std_mps2: 0.5 (edge of the grid)
- turn_rate_1_dps: 2.0
- turn_rate_2_dps: 4.5
- straight_sojourn_s: 160.0 (edge of the grid)
- turn_sojourn_s: 20.0
- turn_exit: uniform

RMSE (m): overall 183.1, straight 141.2, turn 210.9, post_turn 199.6

### IMM, CV + CT (7 modes)

| Start | Sweeps | New settings | Overall RMSE (m) |
|---|---|---|---|
| 1 | 3 | 81 | 181.8 |
| 2 | 2 | 55 | 181.9 |
| 3 | 4 | 115 | 181.6 |

Best setting:

- cv_accel_std_mps2: 0.002 (edge of the grid)
- ct_accel_std_mps2: 0.5 (edge of the grid)
- turn_rate_1_dps: 1.5
- turn_rate_2_dps: 2.5
- turn_rate_3_dps: 4.5
- straight_sojourn_s: 160.0 (edge of the grid)
- turn_sojourn_s: 20.0
- turn_exit: uniform

RMSE (m): overall 181.6, straight 141.5, turn 207.7, post_turn 198.7

Selected: IMM, CV + CT (7 modes).
