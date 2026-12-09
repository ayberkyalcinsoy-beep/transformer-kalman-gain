# Run 2026-12-09_error_analysis_v2

- Config: error_analysis_v2
- Main run: 2026-12-09_final_v2
- Methods: KF, best q, IMM, CV + CT (7 modes), GRU (GRU, seed 1), Transformer (Transformer, seed 1)
- Git commit: 211a7e021bfb0ffc3f2942da665f31456a15ba1f
- Created: 2026-12-09T05:30:57+00:00

## Worst 10 tracks of each method on test_a

Track RMSE after the burn-in, in m; the same track under every method.

| Worst of | Track | KF, best q | IMM, CV + CT (7 modes) | GRU | Transformer | Tags |
|---|---|---|---|---|---|---|
| KF, best q | 167 | 337 | 194 | 176 | 191 | fast turn, high acceleration, consecutive turns, short turn, turn near the start |
| KF, best q | 234 | 324 | 199 | 207 | 206 | fast turn, high acceleration, consecutive turns, short turn, turn near the start |
| KF, best q | 852 | 315 | 167 | 161 | 158 | fast turn, high acceleration, consecutive turns |
| KF, best q | 481 | 308 | 166 | 151 | 144 | fast turn, high acceleration |
| KF, best q | 152 | 308 | 173 | 156 | 163 | fast turn, high acceleration, turn near the start |
| KF, best q | 935 | 306 | 223 | 221 | 215 | fast turn, high acceleration, consecutive turns, turn near the start |
| KF, best q | 188 | 301 | 211 | 194 | 190 | fast turn, high acceleration |
| KF, best q | 97 | 301 | 234 | 204 | 198 | high acceleration, consecutive turns, short turn |
| KF, best q | 379 | 299 | 211 | 183 | 185 | fast turn, high acceleration, turn near the start |
| KF, best q | 264 | 294 | 205 | 161 | 150 | fast turn, high acceleration |
| IMM, CV + CT (7 modes) | 738 | 271 | 259 | 237 | 232 | fast turn, short turn, turn near the start |
| IMM, CV + CT (7 modes) | 990 | 269 | 254 | 237 | 227 | fast turn, consecutive turns, short turn, turn near the start |
| IMM, CV + CT (7 modes) | 964 | 272 | 252 | 234 | 234 | fast turn, high acceleration, consecutive turns, short turn, turn near the start |
| IMM, CV + CT (7 modes) | 927 | 266 | 242 | 233 | 225 | fast turn, consecutive turns, turn near the start |
| IMM, CV + CT (7 modes) | 66 | 294 | 242 | 217 | 205 | fast turn, high acceleration |
| IMM, CV + CT (7 modes) | 244 | 272 | 241 | 224 | 230 | fast turn, consecutive turns, short turn, turn near the start |
| IMM, CV + CT (7 modes) | 328 | 259 | 239 | 222 | 226 | fast turn, consecutive turns, turn near the start |
| IMM, CV + CT (7 modes) | 802 | 283 | 239 | 222 | 218 | high acceleration, consecutive turns, turn near the start |
| IMM, CV + CT (7 modes) | 996 | 269 | 239 | 219 | 230 | fast turn, high acceleration, consecutive turns, short turn, turn near the start |
| IMM, CV + CT (7 modes) | 97 | 301 | 234 | 204 | 198 | high acceleration, consecutive turns, short turn |
| GRU | 738 | 271 | 259 | 237 | 232 | fast turn, short turn, turn near the start |
| GRU | 990 | 269 | 254 | 237 | 227 | fast turn, consecutive turns, short turn, turn near the start |
| GRU | 964 | 272 | 252 | 234 | 234 | fast turn, high acceleration, consecutive turns, short turn, turn near the start |
| GRU | 927 | 266 | 242 | 233 | 225 | fast turn, consecutive turns, turn near the start |
| GRU | 844 | 270 | 230 | 228 | 229 | fast turn, consecutive turns, turn near the start |
| GRU | 364 | 255 | 220 | 226 | 235 | fast turn, short turn, turn near the start |
| GRU | 244 | 272 | 241 | 224 | 230 | fast turn, consecutive turns, short turn, turn near the start |
| GRU | 902 | 241 | 214 | 223 | 219 | consecutive turns, turn near the start |
| GRU | 328 | 259 | 239 | 222 | 226 | fast turn, consecutive turns, turn near the start |
| GRU | 802 | 283 | 239 | 222 | 218 | high acceleration, consecutive turns, turn near the start |
| Transformer | 364 | 255 | 220 | 226 | 235 | fast turn, short turn, turn near the start |
| Transformer | 964 | 272 | 252 | 234 | 234 | fast turn, high acceleration, consecutive turns, short turn, turn near the start |
| Transformer | 738 | 271 | 259 | 237 | 232 | fast turn, short turn, turn near the start |
| Transformer | 244 | 272 | 241 | 224 | 230 | fast turn, consecutive turns, short turn, turn near the start |
| Transformer | 996 | 269 | 239 | 219 | 230 | fast turn, high acceleration, consecutive turns, short turn, turn near the start |
| Transformer | 844 | 270 | 230 | 228 | 229 | fast turn, consecutive turns, turn near the start |
| Transformer | 694 | 265 | 232 | 218 | 228 | fast turn, consecutive turns, short turn, turn near the start |
| Transformer | 990 | 269 | 254 | 237 | 227 | fast turn, consecutive turns, short turn, turn near the start |
| Transformer | 328 | 259 | 239 | 222 | 226 | fast turn, consecutive turns, turn near the start |
| Transformer | 927 | 266 | 242 | 233 | 225 | fast turn, consecutive turns, turn near the start |

## Tags

Share of the tracks with each tag, in %: among all tracks of the set and among the worst tracks of each method.

| Tag | all tracks | KF, best q | IMM, CV + CT (7 modes) | GRU | Transformer |
|---|---|---|---|---|---|
| fast turn | 58 | 90 | 80 | 80 | 100 |
| high acceleration | 29 | 100 | 50 | 20 | 20 |
| consecutive turns | 50 | 50 | 80 | 80 | 80 |
| short turn | 51 | 30 | 60 | 50 | 70 |
| turn near the start | 64 | 50 | 80 | 100 | 100 |

Thresholds: fast_turn_dps 4, high_acceleration_g 1.5, consecutive_gap_s 20, short_turn_s 10, early_turn_s 40

## Shared worst tracks

- KF, best q & IMM, CV + CT (7 modes): 1 of 10
- KF, best q & GRU: 0 of 10
- KF, best q & Transformer: 0 of 10
- IMM, CV + CT (7 modes) & GRU: 7 of 10
- IMM, CV + CT (7 modes) & Transformer: 7 of 10
- GRU & Transformer: 8 of 10

Check: the methods were run again on 23 tracks; the largest difference from the RMSE of the main run is 0.0050 m (allowed 0.05 m).
