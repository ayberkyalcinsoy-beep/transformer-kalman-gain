# Run 2026-12-03_search_gru_unseen_tracks

The memorization of the GRU search with the first 10,000 training tracks (record
[2026-12-03_search_gru_memorization](../2026-12-03_search_gru_memorization/summary.md)) was
measured with the 1,000 validation tracks. Two things could make that measure wrong:

- With 1,000 tracks the validation RMSE has sampling noise, so a memorization of a few metres
  could come from chance.
- The kept epoch of every training and the selected setting were chosen on the validation set,
  so the validation RMSE could be optimistic and the memorization look smaller than it is.

This run measures it again on 20,000 tracks that no model saw and that no choice used: tracks
10,000 to 29,999 of the set train_30k. They come from the same generator with the same settings;
the first 10,000 tracks of train_30k are the train set byte for byte (data check
`extended_sets`, and the script checks it again).

Memorization (unseen tracks) = (unseen minus training) after training − (unseen minus training)
before training. Before training means the fixed gain K0, as in docs/olcutler.md.

The script and its output are in `scripts/` and `logs/`, the numbers in `unseen_tracks.json`. It
ran on commit aa87b0f from the repository root with

    python results/runs/2026-12-03_search_gru_unseen_tracks/scripts/unseen_memorization.py results/runs/2026-12-03_search_gru results/runs/2026-12-03_search_gru_memorization/memorization.json results/runs/2026-12-03_search_gru_unseen_tracks/unseen_tracks.json

It scores K0 and the kept model of every setting with the code of the training runs, on the
CPU with 3 threads. It checks that every model gives on the training tracks the RMSE that the
earlier record measured.

Before training (K0): 233.7 m on the training tracks, 233.3 m on the unseen tracks, 234.0 m on
validation.

| Setting | Parameters | Validation RMSE (m) | Unseen tracks RMSE (m) | Training tracks RMSE (m) | Memorization, validation (m) | Memorization, unseen tracks (m) | Gain over K0 on unseen tracks (m) |
|---|---|---|---|---|---|---|---|
| h32_l1 | 8,072 | 182.3 | 181.4 | 179.7 | +2.3 | +2.1 | 51.9 |
| h64_l1 | 30,472 | 177.2 | 176.6 | 172.4 | +4.6 | +4.5 | 56.8 |
| h128_l1 | 118,280 | 174.2 | 173.9 | 166.8 | +7.1 | +7.4 | 59.4 |
| h32_l2 | 14,408 | 180.8 | 179.8 | 177.6 | +2.9 | +2.5 | 53.5 |
| h64_l2 | 55,432 | 175.4 | 174.6 | 170.1 | +4.9 | +4.8 | 58.7 |
| h128_l2 | 217,352 | 174.9 | 173.9 | 166.0 | +8.6 | +8.2 | 59.5 |
| h64_l1_lr3e-4 | 30,472 | 182.7 | 181.9 | 180.0 | +2.4 | +2.2 | 51.5 |
| h64_l1_lr3e-3 (selected) | 30,472 | 172.7 | 172.1 | 165.9 | +6.5 | +6.5 | 61.3 |

Findings:

- The two measures agree. For every setting the memorization on the 20,000 unseen tracks is
  within 0.4 m of the one on the 1,000 validation tracks. The memorization in the earlier record
  is real, not chance, and choosing on the validation set did not hide part of it.
- Every model is 0.3–1.0 m better on the unseen tracks than on validation, and so is K0
  (0.6 m). The validation tracks are slightly harder; the selection did not make the validation
  RMSE optimistic.
- Most of what the networks learned holds on tracks they never saw: they beat K0 by
  51.5–61.3 m there. Memorization is the 2–8 m that they gain on top of that only on their
  training tracks. For the selected setting: 61.3 m on the unseen tracks and 6.5 m more on the
  training tracks.
- With 30,000 training tracks the same eight settings memorize 1.3–4.1 m (run
  [2026-12-03_search_gru_30k](../2026-12-03_search_gru_30k/summary.md)).
