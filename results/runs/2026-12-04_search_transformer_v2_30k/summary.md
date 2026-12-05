# Search 2026-12-04_search_transformer_v2_30k

One training per setting, the same seed; the selection is the lowest validation RMSE after the burn-in (configs/evaluation.yaml). The memorization is how much the gap between the validation and the training tracks grew in training (docs/olcutler.md); it is reported, not used for the selection.

| Setting | Changes | Parameters | Validation RMSE (m) | Training tracks RMSE (m) | Memorization (m) | Best epoch | Epochs | Minutes | Device |
|---|---|---|---|---|---|---|---|---|---|
| [L16_d32_l1](../2026-12-04_transformer_v2_30k_L16_d32_l1_seed1/summary.md) | `{"device": "cpu", "threads": 3, "model": {"network": {"window": 16, "d_model": 32, "layers": 1, "heads": 2}}, "training": {"learning_rate": 0.001}}` | 14,504 | 175.7 | 174.2 | 2.6 | 94 | 104 | 418 | cpu |
| [L16_d32_l2](../2026-12-04_transformer_v2_30k_L16_d32_l2_seed1/summary.md) | `{"device": "cpu", "threads": 3, "model": {"network": {"window": 16, "d_model": 32, "layers": 2, "heads": 2}}, "training": {"learning_rate": 0.001}}` | 27,208 | 172.3 | 170.4 | 3.0 | 71 | 91 | 693 | cpu |
| [L16_d64_l1](../2026-12-04_transformer_v2_30k_L16_d64_l1_seed1/summary.md) | `{"device": "cpu", "threads": 3, "model": {"network": {"window": 16, "d_model": 64, "layers": 1, "heads": 4}}, "training": {"learning_rate": 0.001}}` | 55,624 | 173.5 | 170.7 | 3.8 | 67 | 71 | 386 | cpu |
| [L16_d64_l2](../2026-12-04_transformer_v2_30k_L16_d64_l2_seed1/summary.md) | `{"device": "cuda", "threads": 1, "model": {"network": {"window": 16, "d_model": 64, "layers": 2, "heads": 4}}, "training": {"learning_rate": 0.001}}` | 105,608 | 171.4 | 167.0 | 5.6 | 47 | 61 | 769 | cuda |
| [L8_d64_l2](../2026-12-04_transformer_v2_30k_L8_d64_l2_seed1/summary.md) | `{"device": "cpu", "threads": 3, "model": {"network": {"window": 8, "d_model": 64, "layers": 2, "heads": 4}}, "training": {"learning_rate": 0.001}}` | 105,608 | 172.3 | 167.4 | 6.0 | 48 | 68 | 509 | cpu |
| [L32_d64_l2](../2026-12-04_transformer_v2_30k_L32_d64_l2_seed1/summary.md) (selected) | `{"device": "cuda", "threads": 1, "model": {"network": {"window": 32, "d_model": 64, "layers": 2, "heads": 4}}, "training": {"learning_rate": 0.001}}` | 105,608 | 169.3 | 165.2 | 5.1 | 59 | 71 | 850 | cuda |
| [L16_d64_l2_lr3e-4](../2026-12-04_transformer_v2_30k_L16_d64_l2_lr3e-4_seed1/summary.md) | `{"device": "cuda", "threads": 1, "model": {"network": {"window": 16, "d_model": 64, "layers": 2, "heads": 4}}, "training": {"learning_rate": 0.0003}}` | 105,608 | 172.1 | 169.1 | 4.1 | 82 | 82 | 935 | cuda |
| [L16_d64_l2_lr3e-3](../2026-12-04_transformer_v2_30k_L16_d64_l2_lr3e-3_seed1/summary.md) | `{"device": "cuda", "threads": 1, "model": {"network": {"window": 16, "d_model": 64, "layers": 2, "heads": 4}}, "training": {"learning_rate": 0.003}}` | 105,608 | 170.7 | 166.3 | 5.5 | 67 | 77 | 903 | cuda |

| | |
|---|---|
| Config | Phase 4: transformer setting search on data v2, 30,000 training tracks, one seed per setting |
| Seed | 1 |
| Selected | L32_d64_l2: 169.3 m |
| Git commit | adb648d81c78478931e75578e06943ce6f80547d |
| Created | 2026-12-04T18:10:00+00:00 |
