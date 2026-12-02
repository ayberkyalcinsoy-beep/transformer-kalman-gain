"""ELEC 642 proje önerisi: ön simülasyon (öneri PDF'indeki Tablo 1 ve Şekil 1).

Senaryo: 110 m/s hızla uçan bir uçak, saniyede 3 derecelik standart dönüşle 180 derece dönüyor.
Radar uçağın konumunu 2 saniyede bir ölçüyor (her eksende 250 m standart sapma).

Karşılaştırılan filtrelerin hepsi sabit hız (CV) modelini kullanıyor:
  - Kalman filtresi, düşük q   (süreç gürültüsü std = 0,5 m/s^2)
  - Kalman filtresi, yüksek q  (std = 6 m/s^2)
  - IMM: düşük q'lu (0,05) ve yüksek q'lu (8) iki CV modunu karıştırıyor

300 Monte Carlo denemesinin evre bazında konum RMSE'sini yazdırır ve tek bir örnek
koşunun grafiğini on_simulasyon.png olarak kaydeder.

Çalıştırma:  python3 on_simulasyon.py      (gereken paketler: numpy, matplotlib)
"""
import numpy as np

# ---------------- Senaryo ----------------
T = 2.0          # radar güncelleme aralığı [s]
V0 = 110.0       # hız [m/s]
R_STD = 250.0    # radar konum hatası, eksen başına standart sapma [m]
# (süre [s], dönüş hızı [derece/s]); ilk 60 s filtrelerin oturması için, değerlendirmeye girmiyor
SEGMENTS = [(60, 0), (60, 0), (60, 3), (90, 0)]
N_MC = 300

SIG_LOW, SIG_HIGH = 0.5, 6.0                       # Kalman filtresi: düşük ve yüksek q
IMM_SIGS = [0.05, 8.0]                             # IMM modları: düşük ve yüksek q
IMM_PI = np.array([[0.98, 0.02], [0.05, 0.95]])    # mod geçiş olasılıkları
IMM_MU0 = [0.95, 0.05]                             # başlangıç mod olasılıkları

# Durum x = [px, py, vx, vy]; sabit hız modeli ve konum ölçümü
F = np.array([[1, 0, T, 0], [0, 1, 0, T], [0, 0, 1, 0], [0, 0, 0, 1]], float)
G = np.array([[T**2 / 2, 0], [0, T**2 / 2], [T, 0], [0, T]], float)
H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], float)
R = R_STD**2 * np.eye(2)
I4 = np.eye(4)


def simulate_truth(sub=200):
    """Gerçek rota: her radar aralığı 'sub' küçük adımla entegre ediliyor."""
    bounds = np.cumsum([s[0] for s in SEGMENTS])
    n = int(round(bounds[-1] / T))
    dt = T / sub
    x = y = th = t = 0.0
    states = [(x, y, V0, 0.0)]
    for _ in range(n):
        for s in range(sub):
            ts = t + (s + 0.5) * dt
            j = min(int(np.searchsorted(bounds, ts, side="right")), len(SEGMENTS) - 1)
            th += np.deg2rad(SEGMENTS[j][1]) * dt
            x += V0 * np.cos(th) * dt
            y += V0 * np.sin(th) * dt
        t += T
        states.append((x, y, V0 * np.cos(th), V0 * np.sin(th)))
    return np.array(states)


def Q(sig):
    """Beyaz gürültü ivmeli CV modelinin süreç gürültüsü kovaryansı."""
    return sig**2 * G @ G.T


def kalman(Z, x0, P0, sig):
    Qk = Q(sig)
    x, P = x0.copy(), P0.copy()
    out = [x.copy()]
    for z in Z:
        x = F @ x                                  # tahmin
        P = F @ P @ F.T + Qk
        S = H @ P @ H.T + R
        K = P @ H.T @ np.linalg.inv(S)             # Kalman kazancı (KalmanNet'in öğreneceği kısım)
        x = x + K @ (z - H @ x)                    # güncelleme: kazanç x inovasyon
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
    for z in Z:
        c = PI.T @ mu                              # karıştırma
        mix = (PI * mu[:, None]) / c[None, :]
        x_mix, P_mix = [], []
        for j in range(M):
            xm = sum(mix[i, j] * xs[i] for i in range(M))
            Pm = sum(mix[i, j] * (Ps[i] + np.outer(xs[i] - xm, xs[i] - xm)) for i in range(M))
            x_mix.append(xm)
            P_mix.append(Pm)
        loglik = np.zeros(M)
        for j in range(M):                         # her mod için Kalman adımı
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
        w = loglik + np.log(c)                     # mod olasılıklarının güncellenmesi
        w -= w.max()
        mu = np.exp(w)
        mu /= mu.sum()
        out.append(sum(mu[j] * xs[j] for j in range(M)))
    return np.array(out)


def run_filters(Z, x0, P0):
    return {"Kalman, düşük q": kalman(Z, x0, P0, SIG_LOW),
            "Kalman, yüksek q": kalman(Z, x0, P0, SIG_HIGH),
            "IMM, 2 CV modu": imm(Z, x0, P0, IMM_SIGS, IMM_PI, IMM_MU0)}


Xt = simulate_truth()
n = len(Xt) - 1
tk = np.arange(1, n + 1) * T                       # ölçüm zamanları [s]
TURN_START, TURN_END = 120.0, 180.0
phases = {"Dönüş öncesi": (tk > 60) & (tk <= TURN_START),   # ilk 60 s (oturma) hariç
          "Dönüşte": (tk > TURN_START) & (tk <= TURN_END),
          "Dönüş sonrası": tk > TURN_END}
x0 = Xt[0].copy()
P0 = np.diag([R_STD**2, R_STD**2, 20.0**2, 20.0**2])

# ---------------- Monte Carlo ----------------
rng = np.random.default_rng(42)
sq = {}
for _ in range(N_MC):
    Z = Xt[1:, :2] + rng.normal(0, R_STD, (n, 2))
    for name, est in run_filters(Z, x0, P0).items():
        sq.setdefault(name, []).append(np.sum((est[1:, :2] - Xt[1:, :2]) ** 2, axis=1))

print(f"Konum RMSE (m), {N_MC} Monte Carlo denemesi")
print(f"{'Filtre':18s}" + "".join(f"{p:>15s}" for p in phases))
for name, rows in sq.items():
    arr = np.array(rows)
    print(f"{name:18s}" + "".join(f"{np.sqrt(arr[:, m].mean()):15.0f}" for m in phases.values()))

arr = np.array(sq["Kalman, düşük q"])
rmse_t = np.sqrt(arr.mean(axis=0))                 # her adımın RMSE'si
base = np.sqrt(arr[:, phases["Dönüş öncesi"]].mean())
i_peak = int(np.argmax(np.where(tk > 60, rmse_t, -1)))
rec = next(tk[i] - TURN_END for i in np.where(tk > TURN_END)[0] if rmse_t[i] < 1.5 * base)
print(f"\nKalman, düşük q: tepe hata {rmse_t[i_peak]:.0f} m (dönüş başladıktan {tk[i_peak] - TURN_START:.0f} s sonra); "
      f"dönüş bittikten {rec:.0f} s sonra hata, düz uçuştaki değerinin 1,5 katının altına iniyor.")

# ---------------- Tek bir örnek koşunun grafiği ----------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

Z = Xt[1:, :2] + np.random.default_rng(7).normal(0, R_STD, (n, 2))
est = run_filters(Z, x0, P0)
k0 = 30                                            # oturma süresini (ilk 60 s) çizme
o = Xt[k0, :2]
km = lambda a: (a[:, :2] - o) / 1000
fig, ax = plt.subplots(figsize=(8, 4))
ax.scatter(*km(Z[k0 - 1:]).T, s=10, color="#9AA3AE", label="Radar ölçümleri")
ax.plot(*km(Xt[k0:]).T, color="#13233A", lw=2.5, label="Gerçek rota")
ax.plot(*km(est["Kalman, yüksek q"][k0:]).T, color="#2A63C4", lw=1.2, label="Kalman, yüksek q")
ax.plot(*km(est["Kalman, düşük q"][k0:]).T, color="#D9772B", lw=2, label="Kalman, düşük q")
ax.set_aspect("equal")
ax.set_xlabel("Doğu (km)")
ax.set_ylabel("Kuzey (km)")
ax.grid(alpha=0.3)
ax.legend(loc="center left")
fig.tight_layout()
fig.savefig("on_simulasyon.png", dpi=150)
print("Grafik kaydedildi: on_simulasyon.png")
