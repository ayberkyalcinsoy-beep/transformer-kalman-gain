import sys
sys.argv = ["x"]  # no plotting in holding_sim2
import numpy as np
import holding_sim2 as hs

TURN_START, TURN_END = 120.0, 180.0  # sim time (s); shown time = sim time - 60
print()
print("Per-filter detail (shown time = sim time - 60 s; turn at 60-120 s shown time)")
for k in hs.names:
    arr = np.array(hs.sq[k])                 # (N, n) squared position errors
    rmse_t = np.sqrt(arr.mean(axis=0))       # per-step RMSE over Monte Carlo runs
    base = np.sqrt(arr[:, hs.phaseA].mean())
    i_peak = int(np.argmax(np.where(hs.shown, rmse_t, -1)))
    after = np.where(hs.tk > TURN_END)[0]
    rec = next((hs.tk[i] - TURN_END for i in after if rmse_t[i] < 1.5 * base), None)
    end_rmse = rmse_t[-1]
    print(f"{k:8s} straight={base:6.0f} m  peak={rmse_t[i_peak]:6.0f} m at shown t={hs.tk[i_peak]-60:5.0f} s  "
          f"recovery(<1.5x straight) after turn end: {rec} s  rmse at end: {end_rmse:5.0f} m")

# overall improvement of each IMM over KF high q in the shown window
hi = np.sqrt(np.array(hs.sq['kf_high'])[:, hs.shown].mean())
for k in ['imm_a', 'imm_b', 'imm_c', 'imm_d']:
    v = np.sqrt(np.array(hs.sq[k])[:, hs.shown].mean())
    print(f"{k}: overall {v:.0f} m vs kf_high {hi:.0f} m -> {100*(hi-v)/hi:.1f}% lower")
print("IMM configs:", {k: (v[0], v[1].tolist()) for k, v in hs.IMM_CONFIGS.items()})
