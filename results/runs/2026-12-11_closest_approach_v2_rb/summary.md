# Run 2026-12-11_closest_approach_v2_rb

- Config: Phase 7: the error by the closest approach of a track to the radar, Test-A of data v2_rb
- Git commit: 6c8e5f9b18118492b5567235e5f778145b976e66
- Created: 2026-12-10T21:56:33+00:00

Run read: results/runs/2026-12-11_final_v2_rb

## test_a

1000 tracks; closest approach to the radar median 74.6 km, 90th percentile 128.8 km. Position RMSE after the burn-in (m) by equal-count bins of the closest approach to the radar; for seeds, the mean of their RMSEs.

| Closest approach to the radar (km) | Tracks | KF, low q | KF, high q | KF, best q | IMM, 2 CV modes (proposal) | IMM, CV + CT (7 modes) | Upper bound (known maneuvers) | GRU (3 seeds) | Transformer (3 seeds) |
|---|---|---|---|---|---|---|---|---|---|
| 0.6-45.5 | 250 | 886 | 144 | 131 | 126 | 97 | 46 | 90 | 91 |
| 45.5-74.6 | 250 | 1106 | 204 | 184 | 179 | 131 | 68 | 119 | 120 |
| 74.6-105.2 | 250 | 1302 | 259 | 234 | 229 | 162 | 89 | 145 | 148 |
| 105.2-150.1 | 250 | 1518 | 338 | 296 | 302 | 205 | 112 | 182 | 185 |

Correlation over tracks between the closest approach to the radar and the excess RMSE over IMM, CV + CT (7 modes):

- KF, low q: +0.33
- KF, high q: +0.49
- KF, best q: +0.63
- IMM, 2 CV modes (proposal): +0.51
- IMM, CV + CT (7 modes): -
- Upper bound (known maneuvers): -0.47
- GRU (3 seeds): -0.38
- Transformer (3 seeds): -0.37
