# Run 2026-12-12_speed_change_adsb

- Config: Phase 6 addendum: the error by the change of ground speed within an adsb.lol test segment (descriptive)
- Git commit: 790b8fc141a460f700ae592aef0e1d2591249647
- Created: 2026-12-12T07:50:32+00:00

Run read: results/runs/2026-12-12_adsb_test_v2

## adsb_test

3290 segments; speed change median 26.8 m/s, 90th percentile 55.7 m/s. Position RMSE after the burn-in (m) by equal-count bins of the speed change; for seeds, the mean of their RMSEs.

| Speed change (m/s) | Segments | KF, best q | IMM, CV + CT (7 modes) | GRU (3 seeds) | Transformer (3 seeds) | KF, best q (adsb.lol) | IMM, CV + CT (7 modes, adsb.lol) | GRU, adsb.lol (3 seeds) | Transformer, adsb.lol (3 seeds) |
|---|---|---|---|---|---|---|---|---|---|
| 1.6-19.3 | 1097 | 217 | 147 | 162 | 150 | 166 | 145 | 139 | 139 |
| 19.3-36.7 | 1097 | 216 | 157 | 236 | 187 | 173 | 151 | 146 | 146 |
| 36.7-134.4 | 1096 | 217 | 174 | 338 | 237 | 181 | 163 | 156 | 156 |

Correlation over segments between the speed change and the excess RMSE over IMM, CV + CT (7 modes):

- KF, best q: -0.57
- IMM, CV + CT (7 modes): -
- GRU (3 seeds): +0.81
- Transformer (3 seeds): +0.80
- KF, best q (adsb.lol): -0.30
- IMM, CV + CT (7 modes, adsb.lol): -0.37
- GRU, adsb.lol (3 seeds): -0.32
- Transformer, adsb.lol (3 seeds): -0.35
