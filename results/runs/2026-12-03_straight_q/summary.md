# Run 2026-12-03_straight_q

Check 3 of the learning checks compares the GRU trained on tracks without turns with the
Kalman filter of low q (sigma_a 0.5 m/s²). This run asks how good a Kalman filter can get on
those tracks: it runs the Kalman filter with several sigma_a on the same 109 validation
tracks without turns, started from the first two measurements, scored after the burn-in.

The script and its output are in `scripts/` and `logs/`; it ran on commit 91509f7 with
`python results/runs/2026-12-03_straight_q/scripts/straight_q.py .` from the repository root.

| sigma_a (m/s²) | RMSE after the burn-in (m) |
|---|---|
| 11.6 ("KF, best q") | 215.3 |
| 0.5 ("KF, low q", the reference of check 3) | 116.2 |
| 0.2 | 103.0 |
| 0.1 | 97.4 |
| 0.05 | 95.2 |
| 0.02 | 94.7 |
| 0.01 | 94.7 |
| 0.001 | 94.7 |

Findings:

- The straight tracks are perfect lines, so the smaller the process noise, the better the
  Kalman filter, down to about 94.7 m: below sigma_a 0.02 m/s² nothing changes. With
  vanishing process noise the gain keeps shrinking as the track grows older; the filter
  fits one line to all past measurements.
- The GRU of check 3 reached 95.9 m on these tracks (run 2026-12-03_learning_checks_2),
  1.2 m above this limit. It beats the reference of check 3 (116.2 m) because that
  reference is not the best filter for straight tracks.
