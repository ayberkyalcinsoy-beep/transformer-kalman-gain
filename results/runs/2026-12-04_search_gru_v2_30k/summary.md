# Search 2026-12-04_search_gru_v2_30k

One training per setting, the same seed; the selection is the lowest validation RMSE after the burn-in (configs/evaluation.yaml). The memorization is how much the gap between the validation and the training tracks grew in training (docs/olcutler.md); it is reported, not used for the selection.

| Setting | Changes | Parameters | Validation RMSE (m) | Training tracks RMSE (m) | Memorization (m) | Best epoch | Epochs | Minutes |
|---|---|---|---|---|---|---|---|---|
| [h32_l1](../2026-12-04_gru_v2_30k_h32_l1_seed1/summary.md) | `{"model": {"network": {"hidden_size": 32, "layers": 1}}, "training": {"learning_rate": 0.001}}` | 8,072 | 173.9 | 173.0 | 2.0 | 78 | 91 | 128 |
| [h64_l1](../2026-12-04_gru_v2_30k_h64_l1_seed1/summary.md) | `{"model": {"network": {"hidden_size": 64, "layers": 1}}, "training": {"learning_rate": 0.001}}` | 30,472 | 171.0 | 168.9 | 3.1 | 79 | 79 | 130 |
| [h128_l1](../2026-12-04_gru_v2_30k_h128_l1_seed1/summary.md) (selected) | `{"model": {"network": {"hidden_size": 128, "layers": 1}}, "training": {"learning_rate": 0.001}}` | 118,280 | 167.4 | 161.9 | 6.5 | 46 | 65 | 129 |
| [h32_l2](../2026-12-04_gru_v2_30k_h32_l2_seed1/summary.md) | `{"model": {"network": {"hidden_size": 32, "layers": 2}}, "training": {"learning_rate": 0.001}}` | 14,408 | 173.0 | 171.4 | 2.7 | 78 | 78 | 137 |
| [h64_l2](../2026-12-04_gru_v2_30k_h64_l2_seed1/summary.md) | `{"model": {"network": {"hidden_size": 64, "layers": 2}}, "training": {"learning_rate": 0.001}}` | 55,432 | 170.2 | 167.4 | 3.8 | 78 | 79 | 165 |
| [h128_l2](../2026-12-04_gru_v2_30k_h128_l2_seed1/summary.md) | `{"model": {"network": {"hidden_size": 128, "layers": 2}}, "training": {"learning_rate": 0.001}}` | 217,352 | 169.0 | 164.4 | 5.7 | 26 | 46 | 131 |
| [h64_l1_lr3e-4](../2026-12-04_gru_v2_30k_h64_l1_lr3e-4_seed1/summary.md) | `{"model": {"network": {"hidden_size": 64, "layers": 1}}, "training": {"learning_rate": 0.0003}}` | 30,472 | 173.4 | 172.1 | 2.4 | 82 | 89 | 112 |
| [h64_l1_lr3e-3](../2026-12-04_gru_v2_30k_h64_l1_lr3e-3_seed1/summary.md) | `{"model": {"network": {"hidden_size": 64, "layers": 1}}, "training": {"learning_rate": 0.003}}` | 30,472 | 167.7 | 164.6 | 4.2 | 59 | 79 | 100 |

| | |
|---|---|
| Config | Phase 4: GRU setting search on data v2, 30,000 training tracks, one seed per setting |
| Seed | 1 |
| Selected | h128_l1: 167.4 m |
| Git commit | f407484cbe00e2c672db6638fbda926b7e639423 |
| Created | 2026-12-04T08:05:50+00:00 |
