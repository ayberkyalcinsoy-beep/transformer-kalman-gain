# Run 2026-12-03_search_gru_memorization

The GRU setting search with the first 10,000 training tracks (run
[2026-12-03_search_gru](../2026-12-03_search_gru/summary.md)) ran before the trainings measured
memorization (docs/olcutler.md). This run measures it afterwards for the kept model of every
setting: the RMSE after the burn-in on the 10,000 training tracks and on the 1,000 validation
tracks, before training (the fixed gain K0) and after.

Memorization = (validation minus training) after training − (validation minus training) before
training.

The script and its output are in `scripts/` and `logs/`, the numbers in `memorization.json`. It
ran on commit 0281b56 from the repository root with

    python results/runs/2026-12-03_search_gru_memorization/scripts/search_memorization.py results/runs/2026-12-03_search_gru results/runs/2026-12-03_search_gru_memorization/memorization.json .

It scores the models with the code of the training runs, on the CPU with 3 threads, and checks
for every model that its validation RMSE is the one its training recorded.

Before training (K0): 233.7 m on the training tracks, 234.0 m on validation; validation minus
training: +0.31 m.

| Setting | Parameters | Validation RMSE (m) | Training tracks RMSE (m) | Validation minus training (m) | Memorization (m) | Share of the validation gain over K0 |
|---|---|---|---|---|---|---|
| h32_l1 | 8,072 | 182.3 | 179.7 | +2.7 | +2.3 | 4.5% |
| h64_l1 | 30,472 | 177.2 | 172.4 | +4.9 | +4.6 | 8.0% |
| h128_l1 | 118,280 | 174.2 | 166.8 | +7.4 | +7.1 | 11.8% |
| h32_l2 | 14,408 | 180.8 | 177.6 | +3.2 | +2.9 | 5.4% |
| h64_l2 | 55,432 | 175.4 | 170.1 | +5.2 | +4.9 | 8.4% |
| h128_l2 | 217,352 | 174.9 | 166.0 | +8.9 | +8.6 | 14.5% |
| h64_l1_lr3e-4 | 30,472 | 182.7 | 180.0 | +2.7 | +2.4 | 4.7% |
| h64_l1_lr3e-3 (selected) | 30,472 | 172.7 | 165.9 | +6.8 | +6.5 | 10.7% |

Findings:

- With the default learning rate (0.001), memorization grows with the size of the network:
  about 2–3 m with 32 hidden units, about 5 m with 64 and 7–9 m with 128. The larger networks
  gain more on the training tracks than on validation, but they are still better on validation.
- The selected setting memorizes 6.5 m, 10.7% of its gain over K0 on validation (61.3 m). The
  same network with the default learning rate (h64_l1) memorizes 4.6 m and reaches 177.2 m.
- The slowest learning rate (h64_l1_lr3e-4) memorizes as little as the smallest network, but it
  stopped at the epoch limit (epoch 310 of 310) at 182.7 m.
- The selection stays the lowest validation RMSE; memorization is reported, not used for it.
  On 3 Dec the training data grew to 30,000 tracks (PLAN.md, deviations from the proposal), and
  the search was repeated with them; this record is the reference for its memorization.

Provenance: the trainings of h32_l1, h64_l1 and h128_l1 recorded commit 33b2b41, the other five
91509f7. Commit 91509f7 was made while the search ran and changed only
`configs/compare_gru.yaml` and a test. The workers of a search import the code once, when they
start, so all eight trainings ran the same code.
