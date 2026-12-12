# Run 2026-12-11_tuning_adsb

- Config: Phase 6 addendum: q of the Kalman filter and the 7-mode IMM, searched on the adsb.lol validation day
- Git commit: e46216542033ac49423e4f3b6b03d9a170c41789
- Set: adsb_validation, 3311 tracks; objective: overall position RMSE
- Settings evaluated: 217

## Kalman filter

Best acceleration std 2.53 m/s² with RMSE (m): overall 172.2, straight 158.0, turn 237.0, post_turn 205.3

## IMM

### IMM, CV + CT (7 modes)

| Start | Sweeps | New settings | Overall RMSE (m) |
|---|---|---|---|
| 1 | 4 | 110 | 152.4 |
| 2 | 2 | 34 | 152.4 |
| 3 | 3 | 42 | 152.4 |

Best setting:

- cv_accel_std_mps2: 0.5
- ct_accel_std_mps2: 1.0
- turn_rate_1_dps: 0.5 (edge of the grid)
- turn_rate_2_dps: 1.0
- turn_rate_3_dps: 1.5
- straight_sojourn_s: 160.0 (edge of the grid)
- turn_sojourn_s: 10.0
- turn_exit: uniform

RMSE (m): overall 152.4, straight 140.9, turn 198.0, post_turn 184.8

Selected: IMM, CV + CT (7 modes).
