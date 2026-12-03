# Search 2026-12-03_search_gru

One training per setting, the same seed; the selection is the lowest validation RMSE after the burn-in (configs/evaluation.yaml).

| Setting | Changes | Parameters | Validation RMSE (m) | Best epoch | Epochs | Minutes |
|---|---|---|---|---|---|---|
| [h32_l1](../2026-12-03_gru_h32_l1_seed1/summary.md) | `{"model": {"network": {"hidden_size": 32, "layers": 1}}, "training": {"learning_rate": 0.001}}` | 8,072 | 182.3 | 178 | 198 | 78 |
| [h64_l1](../2026-12-03_gru_h64_l1_seed1/summary.md) | `{"model": {"network": {"hidden_size": 64, "layers": 1}}, "training": {"learning_rate": 0.001}}` | 30,472 | 177.2 | 89 | 109 | 52 |
| [h128_l1](../2026-12-03_gru_h128_l1_seed1/summary.md) | `{"model": {"network": {"hidden_size": 128, "layers": 1}}, "training": {"learning_rate": 0.001}}` | 118,280 | 174.2 | 49 | 69 | 38 |
| [h32_l2](../2026-12-03_gru_h32_l2_seed1/summary.md) | `{"model": {"network": {"hidden_size": 32, "layers": 2}}, "training": {"learning_rate": 0.001}}` | 14,408 | 180.8 | 164 | 184 | 99 |
| [h64_l2](../2026-12-03_gru_h64_l2_seed1/summary.md) | `{"model": {"network": {"hidden_size": 64, "layers": 2}}, "training": {"learning_rate": 0.001}}` | 55,432 | 175.4 | 78 | 98 | 62 |
| [h128_l2](../2026-12-03_gru_h128_l2_seed1/summary.md) | `{"model": {"network": {"hidden_size": 128, "layers": 2}}, "training": {"learning_rate": 0.001}}` | 217,352 | 174.9 | 33 | 53 | 47 |
| [h64_l1_lr3e-4](../2026-12-03_gru_h64_l1_lr3e-4_seed1/summary.md) | `{"model": {"network": {"hidden_size": 64, "layers": 1}}, "training": {"learning_rate": 0.0003}}` | 30,472 | 182.7 | 310 | 310 | 129 |
| [h64_l1_lr3e-3](../2026-12-03_gru_h64_l1_lr3e-3_seed1/summary.md) (selected) | `{"model": {"network": {"hidden_size": 64, "layers": 1}}, "training": {"learning_rate": 0.003}}` | 30,472 | 172.7 | 67 | 87 | 39 |

| | |
|---|---|
| Config | Phase 3: GRU setting search, one seed per setting |
| Seed | 1 |
| Selected | h64_l1_lr3e-3: 172.7 m |
| Git commit | 33b2b41c5d2f73c57eb7ce84fc020208511dd9ba |
| Created | 2026-12-03T09:08:20+00:00 |
