# Search 2026-12-03_search_gru_30k

One training per setting, the same seed; the selection is the lowest validation RMSE after the burn-in (configs/evaluation.yaml). The memorization is how much the gap between the validation and the training tracks grew in training (docs/olcutler.md); it is reported, not used for the selection.

| Setting | Changes | Parameters | Validation RMSE (m) | Training tracks RMSE (m) | Memorization (m) | Best epoch | Epochs | Minutes |
|---|---|---|---|---|---|---|---|---|
| [h32_l1](../2026-12-03_gru_30k_h32_l1_seed1/summary.md) | `{"model": {"network": {"hidden_size": 32, "layers": 1}}, "training": {"learning_rate": 0.001}}` | 8,072 | 178.0 | 176.3 | 1.3 | 90 | 101 | 121 |
| [h64_l1](../2026-12-03_gru_30k_h64_l1_seed1/summary.md) | `{"model": {"network": {"hidden_size": 64, "layers": 1}}, "training": {"learning_rate": 0.001}}` | 30,472 | 169.5 | 167.3 | 1.6 | 92 | 93 | 129 |
| [h128_l1](../2026-12-03_gru_30k_h128_l1_seed1/summary.md) (selected) | `{"model": {"network": {"hidden_size": 128, "layers": 1}}, "training": {"learning_rate": 0.001}}` | 118,280 | 168.2 | 164.3 | 3.3 | 58 | 66 | 109 |
| [h32_l2](../2026-12-03_gru_30k_h32_l2_seed1/summary.md) | `{"model": {"network": {"hidden_size": 32, "layers": 2}}, "training": {"learning_rate": 0.001}}` | 14,408 | 177.1 | 175.2 | 1.4 | 102 | 107 | 168 |
| [h64_l2](../2026-12-03_gru_30k_h64_l2_seed1/summary.md) | `{"model": {"network": {"hidden_size": 64, "layers": 2}}, "training": {"learning_rate": 0.001}}` | 55,432 | 170.5 | 166.9 | 3.1 | 84 | 88 | 172 |
| [h128_l2](../2026-12-03_gru_30k_h128_l2_seed1/summary.md) | `{"model": {"network": {"hidden_size": 128, "layers": 2}}, "training": {"learning_rate": 0.001}}` | 217,352 | 168.6 | 164.0 | 4.1 | 31 | 51 | 134 |
| [h64_l1_lr3e-4](../2026-12-03_gru_30k_h64_l1_lr3e-4_seed1/summary.md) | `{"model": {"network": {"hidden_size": 64, "layers": 1}}, "training": {"learning_rate": 0.0003}}` | 30,472 | 176.0 | 174.0 | 1.4 | 103 | 111 | 132 |
| [h64_l1_lr3e-3](../2026-12-03_gru_30k_h64_l1_lr3e-3_seed1/summary.md) | `{"model": {"network": {"hidden_size": 64, "layers": 1}}, "training": {"learning_rate": 0.003}}` | 30,472 | 168.9 | 165.9 | 2.5 | 58 | 62 | 77 |

| | |
|---|---|
| Config | Phase 3: GRU setting search with 30,000 training tracks, one seed per setting |
| Seed | 1 |
| Selected | h128_l1: 168.2 m |
| Git commit | aa87b0fec6c9f182b753739eb6deee5f552eb7f2 |
| Created | 2026-12-03T13:17:07+00:00 |
