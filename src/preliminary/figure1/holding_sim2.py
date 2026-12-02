import json
import sys
import numpy as np

# Example scenario: aircraft making a 180-degree standard-rate turn, tracked by a ground radar
T = 2.0          # measurement period [s]
V0 = 110.0       # speed [m/s]
R_STD = 250.0    # radar position error per axis (std) [m]
SEGMENTS = [(60, 0, 0), (60, 0, 0), (60, 3, 0), (90, 0, 0)]  # first 60 s = burn-in (filters converge, not shown)
BURN = 30  # steps (60 s)
SIG_LOW, SIG_HIGH = 0.5, 6.0

F = np.array([[1, 0, T, 0], [0, 1, 0, T], [0, 0, 1, 0], [0, 0, 0, 1]], float)
G = np.array([[T**2 / 2, 0], [0, T**2 / 2], [T, 0], [0, T]], float)
H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], float)
R = R_STD**2 * np.eye(2)
I4 = np.eye(4)


def simulate_truth(sub=200):
    bounds = np.cumsum([s[0] for s in SEGMENTS])
    n = int(round(bounds[-1] / T))
    dt = T / sub
    x = y = th = t = 0.0
    v = V0
    states = [(x, y, v * np.cos(th), v * np.sin(th))]
    for _ in range(n):
        for s in range(sub):
            ts = t + (s + 0.5) * dt
            j = min(int(np.searchsorted(bounds, ts, side="right")), len(SEGMENTS) - 1)
            th += np.deg2rad(SEGMENTS[j][1]) * dt
            v += SEGMENTS[j][2] * dt
            x += v * np.cos(th) * dt
            y += v * np.sin(th) * dt
        t += T
        states.append((x, y, v * np.cos(th), v * np.sin(th)))
    return np.array(states)


def Q(sig):
    return sig**2 * G @ G.T


def kf(Z, x0, P0, sig):
    Qk = Q(sig)
    x, P = x0.copy(), P0.copy()
    out = [x.copy()]
    for z in Z:
        x = F @ x
        P = F @ P @ F.T + Qk
        S = H @ P @ H.T + R
        K = P @ H.T @ np.linalg.inv(S)
        x = x + K @ (z - H @ x)
        P = (I4 - K @ H) @ P
        out.append(x.copy())
    return np.array(out)


def imm(Z, x0, P0, sigs, PI, mu0):
    M = len(sigs)
    Qs = [Q(s) for s in sigs]
    xs = [x0.copy() for _ in range(M)]
    Ps = [P0.copy() for _ in range(M)]
    mu = np.array(mu0, float)
    out = [x0.copy()]
    mus = [mu.copy()]
    for z in Z:
        c = PI.T @ mu
        mix = (PI * mu[:, None]) / c[None, :]
        x_mix, P_mix = [], []
        for j in range(M):
            xm = sum(mix[i, j] * xs[i] for i in range(M))
            Pm = sum(mix[i, j] * (Ps[i] + np.outer(xs[i] - xm, xs[i] - xm)) for i in range(M))
            x_mix.append(xm)
            P_mix.append(Pm)
        loglik = np.zeros(M)
        for j in range(M):
            x = F @ x_mix[j]
            P = F @ P_mix[j] @ F.T + Qs[j]
            S = H @ P @ H.T + R
            Si = np.linalg.inv(S)
            nu = z - H @ x
            K = P @ H.T @ Si
            xs[j] = x + K @ nu
            Ps[j] = (I4 - K @ H) @ P
            _, logdet = np.linalg.slogdet(2 * np.pi * S)
            loglik[j] = -0.5 * nu @ Si @ nu - 0.5 * logdet
        w = loglik + np.log(c)
        w -= w.max()
        mu = np.exp(w)
        mu /= mu.sum()
        out.append(sum(mu[j] * xs[j] for j in range(M)))
        mus.append(mu.copy())
    return np.array(out), np.array(mus)


Xt = simulate_truth()
n = len(Xt) - 1
tk = np.arange(1, n + 1) * T
phaseA = (tk > 60) & (tk <= 120)     # straight leg after burn-in (no maneuver yet)
phaseB = (tk > 120) & (tk <= 180)    # the turn
phaseC = tk > 180                    # return leg (includes recovery)
shown = tk > 60

P0 = np.diag([R_STD**2, R_STD**2, 20.0**2, 20.0**2])
x0 = Xt[0].copy()

IMM_CONFIGS = {
    "imm_a": ([0.5, 6.0], np.array([[0.95, 0.05], [0.10, 0.90]]), [0.9, 0.1]),
    "imm_b": ([0.1, 6.0], np.array([[0.98, 0.02], [0.05, 0.95]]), [0.95, 0.05]),
    "imm_c": ([0.05, 8.0], np.array([[0.98, 0.02], [0.05, 0.95]]), [0.95, 0.05]),
    "imm_d": ([0.2, 6.0], np.array([[0.97, 0.03], [0.07, 0.93]]), [0.95, 0.05]),
}

rng = np.random.default_rng(42)
N = 300
names = ["kf_low", "kf_high"] + list(IMM_CONFIGS)
sq = {k: [] for k in names}
for _ in range(N):
    Z = Xt[1:, :2] + rng.normal(0, R_STD, (n, 2))
    ests = {"kf_low": kf(Z, x0, P0, SIG_LOW), "kf_high": kf(Z, x0, P0, SIG_HIGH)}
    for k, (sigs, PI, mu0) in IMM_CONFIGS.items():
        ests[k] = imm(Z, x0, P0, sigs, PI, mu0)[0]
    for k, e in ests.items():
        sq[k].append(np.sum((e[1:, :2] - Xt[1:, :2]) ** 2, axis=1))

print(f"{'filter':8s} {'A: first leg':>13s} {'B: turn':>9s} {'C: return':>10s} {'overall':>8s}  (RMSE, m; {N} Monte Carlo runs)")
for k in names:
    arr = np.array(sq[k])
    r = lambda m: np.sqrt(arr[:, m].mean())
    print(f"{k:8s} {r(phaseA):13.0f} {r(phaseB):9.0f} {r(phaseC):10.0f} {r(shown):8.0f}")

choice = sys.argv[1] if len(sys.argv) > 1 else None
if choice:
    rng2 = np.random.default_rng(7)
    Z = Xt[1:, :2] + rng2.normal(0, R_STD, (n, 2))
    e_low = kf(Z, x0, P0, SIG_LOW)
    e_high = kf(Z, x0, P0, SIG_HIGH)
    sigs, PI, mu0 = IMM_CONFIGS[choice]
    e_imm, mus = imm(Z, x0, P0, sigs, PI, mu0)
    print("IMM high-mode prob by phase (this run):",
          [round(float(mus[1:, 1][m].mean()), 2) for m in (phaseA, phaseB, phaseC)])

    origin = Xt[BURN, :2]

    def pts(a):
        a = a - origin
        return [{"x": round(float(p[0]) / 1000, 2), "y": round(float(p[1]) / 1000, 2)} for p in a]

    data = {"truth": pts(Xt[BURN:, :2]), "meas": pts(Z[BURN:]), "kf_low": pts(e_low[BURN:, :2]),
            "kf_high": pts(e_high[BURN:, :2]), "imm": pts(e_imm[BURN:, :2])}
    with open("holding_points.json", "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print({k: len(v) for k, v in data.items()})
    # shift for plotting
    Xt = Xt.copy(); Xt[:, :2] -= origin
    Z = Z - origin
    e_low = e_low.copy(); e_low[:, :2] -= origin
    e_high = e_high.copy(); e_high[:, :2] -= origin
    e_imm = e_imm.copy(); e_imm[:, :2] -= origin
    Xt, Z, e_low, e_high, e_imm = Xt[BURN:], Z[BURN:], e_low[BURN:], e_high[BURN:], e_imm[BURN:]

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(Xt[:, 0] / 1000, Xt[:, 1] / 1000, "k-", lw=2, label="truth")
    ax.scatter(Z[:, 0] / 1000, Z[:, 1] / 1000, s=6, c="0.6", label="measurements")
    ax.plot(e_low[:, 0] / 1000, e_low[:, 1] / 1000, "-", c="tab:orange", label="KF low q")
    ax.plot(e_high[:, 0] / 1000, e_high[:, 1] / 1000, "-", c="tab:blue", lw=0.8, label="KF high q")
    ax.plot(e_imm[:, 0] / 1000, e_imm[:, 1] / 1000, "-", c="tab:green", label=f"IMM ({choice})")
    ax.set_aspect("equal")
    ax.legend(fontsize=8)
    ax.set_xlabel("x (km)")
    ax.set_ylabel("y (km)")
    fig.tight_layout()
    fig.savefig("holding_check2.png", dpi=110)
    print("png saved")
