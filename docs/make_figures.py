"""Regenerates the illustrative figures of the README (English labels).

- The ECG shown in the pipeline figures is SYNTHETIC (sum of Gaussian waves plus 50 Hz noise
  and baseline wander), processed with filters equivalent to the ones of the MATLAB prototype.
- The classifier figures use the real synthetic training set (training/trainingDataset.mat)
  and the trained weights used in the Arduino sketch.
Run:  python3 docs/make_figures.py   (needs numpy, scipy, matplotlib)
"""
import os
import numpy as np
import scipy.io as sio
from scipy import signal
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "images")
FS = 200
BLUE, RED, GREEN, GREY = "#1d4ed8", "#dc2626", "#16a34a", "#64748b"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})

def synth_ecg(rr, fs=FS, noise=0.02, seed=0):
    """Synthetic ECG: P, Q, R, S, T waves as Gaussians at each beat; returns (t, ecg, r_times)."""
    rng = np.random.default_rng(seed)
    r_times = np.cumsum(rr)
    T = r_times[-1] + 1.0
    t = np.arange(0, T, 1 / fs)
    ecg = np.zeros_like(t)
    waves = [(-0.20, 0.12, 0.025), (-0.045, -0.15, 0.010), (0.0, 1.0, 0.012), (0.04, -0.25, 0.012), (0.27, 0.30, 0.050)]
    for rt in r_times:
        for dt, amp, w in waves:
            ecg += amp * np.exp(-((t - rt - dt) ** 2) / (2 * w ** 2))
    ecg += 0.10 * np.sin(2 * np.pi * 0.3 * t)          # baseline wander (respiration)
    ecg += 0.06 * np.sin(2 * np.pi * 50 * t)           # mains interference
    ecg += noise * rng.standard_normal(len(t))
    return t, ecg, r_times

def pipeline(x, fs=FS):
    b, a = signal.iirnotch(50, 30, fs); notch = signal.filtfilt(b, a, x)
    b, a = signal.butter(2, 2.9, "highpass", fs=fs); hp = signal.filtfilt(b, a, notch)
    b, a = signal.butter(2, [9, 17], "bandpass", fs=fs); bp = signal.filtfilt(b, a, hp)
    der = np.gradient(bp)
    rect = np.abs(der)
    return notch, hp, bp, der, rect

def detect(rect, ref, fs=FS):
    """Find QRS complexes on the rectified signal, then snap each one to the R maximum of the filtered ECG."""
    pk, _ = signal.find_peaks(rect, height=0.35 * rect.max(), distance=int(0.3 * fs))
    half = int(0.08 * fs)
    snapped = [max(0, p - half) + int(np.argmax(ref[max(0, p - half):p + half])) for p in pk]
    return np.unique(snapped)

def stats_from_peaks(pk, fs=FS):
    rr = np.diff(pk) / fs
    return rr, 60 / rr.mean() if len(rr) else 0, rr.std()

W = np.array([94.4558, 5.2662]); B = -18.0
def perceptron(std_s, bpm):
    a = W[0] * std_s + W[1] * bpm / 100 + B
    return 1 / (1 + np.exp(-a))

# ---------- 1. pipeline stages ----------
rng = np.random.default_rng(3)
rr_normal = 0.83 + 0.025 * rng.standard_normal(14)
t, ecg, rt = synth_ecg(rr_normal)
notch, hp, bp, der, rect = pipeline(ecg)
sl = (t >= 1.0) & (t <= 5.0)
panels = [("1. Raw ECG (baseline wander + 50 Hz noise)", ecg), ("2. 50 Hz notch filter", notch),
          ("3. High-pass 2.9 Hz (attenuates T wave and baseline)", hp), ("4. Band-pass around 13 Hz (QRS energy)", bp),
          ("5. Derivative", der), ("6. Rectification: R peaks stand out", rect)]
fig, axs = plt.subplots(6, 1, figsize=(9, 9), sharex=True)
for ax, (ttl, y) in zip(axs, panels):
    ax.plot(t[sl], y[sl], color=RED if ttl[0] != "6" else BLUE, lw=1.1)
    ax.set_title(ttl, loc="left", fontsize=10, color="#0f172a"); ax.set_yticks([]); ax.spines["left"].set_visible(False)
axs[-1].set_xlabel("Time [s]")
fig.suptitle("Signal-processing pipeline (illustrative, synthetic ECG, fs = 200 Hz)", fontsize=12, fontweight="bold")
fig.tight_layout(rect=[0, 0, 1, 0.97]); fig.savefig(f"{OUT}/pipeline_stages.png", dpi=170); plt.close(fig)

# ---------- 2. R-peak detection ----------
pk = detect(rect, hp)
fig, axs = plt.subplots(2, 1, figsize=(9, 5.4), sharex=True)
axs[0].plot(t[sl], rect[sl], color=BLUE, lw=1.2); axs[0].set_title("Processed signal", loc="left", fontsize=10)
axs[1].plot(t[sl], ecg[sl], color="#0891b2", lw=1.1); axs[1].set_title("Original ECG with detected R peaks", loc="left", fontsize=10)
m = sl[pk]; axs[0].plot(t[pk][m], rect[pk][m], "o", mfc="none", mec=RED, ms=9)
axs[1].plot(t[pk][m], ecg[pk][m], "o", mfc="none", mec=RED, ms=9, label="R peak")
axs[1].legend(frameon=False, loc="upper right"); axs[1].set_xlabel("Time [s]")
for ax in axs: ax.set_yticks([]); ax.spines["left"].set_visible(False)
fig.tight_layout(); fig.savefig(f"{OUT}/r_peak_detection.png", dpi=170); plt.close(fig)

# ---------- 3. notch filter ----------
w0 = 2 * np.pi * 50 / FS; r = 0.95
zeros = [np.exp(1j * w0), np.exp(-1j * w0)]; poles = [r * np.exp(1j * w0), r * np.exp(-1j * w0)]
b = np.poly(zeros).real; a = np.poly(poles).real
w, h = signal.freqz(b, a, worN=2048, fs=FS)
h = h / np.abs(h[np.argmin(np.abs(w - 5))])
fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.8), gridspec_kw={"width_ratios": [1.6, 1]})
axs[0].plot(w, np.abs(h), color="#0284c7"); axs[0].set_xlabel("Frequency [Hz]"); axs[0].set_ylabel("Magnitude")
axs[0].set_title("50 Hz notch filter: magnitude response", loc="left", fontsize=10); axs[0].set_xlim(0, 100)
th = np.linspace(0, 2 * np.pi, 400); axs[1].plot(np.cos(th), np.sin(th), color="#cbd5e1", lw=1)
axs[1].plot(np.real(zeros), np.imag(zeros), "o", mfc="none", mec=BLUE, label="zeros")
axs[1].plot(np.real(poles), np.imag(poles), "x", color=RED, label="poles")
axs[1].set_aspect("equal"); axs[1].set_title("Pole-zero plot (z-plane)", loc="left", fontsize=10); axs[1].legend(frameon=False, loc="lower left", fontsize=8)
axs[1].set_xlabel("Real part"); axs[1].set_ylabel("Imaginary part")
fig.tight_layout(); fig.savefig(f"{OUT}/notch_filter_50hz.png", dpi=170); plt.close(fig)

# ---------- 4. classifier: confusion matrix + decision boundary (real training set) ----------
d = sio.loadmat(os.path.join(HERE, "..", "training", "trainingDataset.mat"))
P = d["P"]; T = d["T"].ravel().astype(int)           # P[0]=RR std [s], P[1]=mean BPM/100
y = perceptron(P[0], P[1] * 100); pred = (y > 0.5).astype(int)
acc = (pred == T).mean()
cm = np.array([[((T == 0) & (pred == 0)).sum(), ((T == 0) & (pred == 1)).sum()],
               [((T == 1) & (pred == 0)).sum(), ((T == 1) & (pred == 1)).sum()]])
fig, ax = plt.subplots(figsize=(4.6, 4.2))
ax.imshow(cm, cmap="Blues")
for i in range(2):
    for j in range(2):
        ax.text(j, i, f"{cm[i, j]}\n{cm[i, j] / cm[i].sum():.1%}", ha="center", va="center", fontsize=12,
                color="white" if cm[i, j] > cm.max() / 2 else "#0f172a")
ax.set_xticks([0, 1], ["No AF", "AF"]); ax.set_yticks([0, 1], ["No AF", "AF"])
ax.set_xlabel("Predicted class"); ax.set_ylabel("True class")
ax.set_title(f"Confusion matrix, all {len(T):,} synthetic samples\noverall accuracy {acc:.1%}", fontsize=10)
for s in ax.spines.values(): s.set_visible(False)
fig.tight_layout(); fig.savefig(f"{OUT}/confusion_matrices.png", dpi=170); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.2, 4.6))
ax.scatter(P[0][T == 0], P[1][T == 0] * 100, s=9, alpha=.45, color=BLUE, label="No AF (synthetic)")
ax.scatter(P[0][T == 1], P[1][T == 1] * 100, s=9, alpha=.45, color=RED, label="AF (synthetic)")
xs = np.linspace(0, P[0].max(), 100); ax.plot(xs, (-(B + W[0] * xs) / W[1]) * 100, color="#0f172a", lw=2, label="Decision boundary (y = 0.5)")
ax.set_xlabel("Standard deviation of RR intervals [s]"); ax.set_ylabel("Average heart rate [bpm]")
ax.set_ylim(P[1].min() * 100 - 5, P[1].max() * 100 + 5); ax.set_title("Linear classifier on the training set", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(f"{OUT}/decision_boundary.png", dpi=170); plt.close(fig)

# ---------- 5. MATLAB-style output: normal vs AF ----------
def make_case(rr, seed):
    t, ecg, _ = synth_ecg(rr, seed=seed); _, hp_, _, _, rect = pipeline(ecg); pk = detect(rect, hp_)
    rrs, bpm, sd = stats_from_peaks(pk); return t, ecg, pk, bpm, sd, perceptron(sd, bpm)
rng = np.random.default_rng(7)
rr_af = np.clip(0.55 + 0.20 * rng.standard_normal(26), 0.30, 1.2)
cases = [("Sinus rhythm", make_case(rr_normal, 1)), ("Irregular, fast rhythm", make_case(rr_af, 2))]
fig, axs = plt.subplots(2, 1, figsize=(9, 5.6))
for ax, (name, (t, ecg, pk, bpm, sd, yv)) in zip(axs, cases):
    m = (t >= 1) & (t <= 9); ax.plot(t[m], ecg[m], color="#dc143c", lw=1.1)
    ax.plot(t[pk][(t[pk] >= 1) & (t[pk] <= 9)], ecg[pk][(t[pk] >= 1) & (t[pk] <= 9)], "o", mfc="none", mec="#0000cd")
    ax.set_ylabel("ECG [a.u.]"); ax.grid(alpha=.25)
    res = "Possible atrial fibrillation identified" if yv > 0.5 else "No arrhythmia identified"
    ax.set_title(f"{name}: mean {bpm:.0f} bpm, RR std {sd:.3f} s, perceptron output {yv:.2f}", loc="left", fontsize=10)
    ax.text(0.99, 0.08, f"Automatic diagnosis: {res}", transform=ax.transAxes, ha="right", fontsize=10, fontweight="bold",
            color=RED if yv > 0.5 else GREEN, bbox=dict(boxstyle="round,pad=.3", fc="white", ec="#cbd5e1"))
axs[-1].set_xlabel("Time [s]")
fig.suptitle("Prototype output (illustrative, synthetic ECG)", fontsize=12, fontweight="bold")
fig.tight_layout(rect=[0, 0, 1, 0.96]); fig.savefig(f"{OUT}/matlab_output.png", dpi=170); plt.close(fig)

# ---------- 6. cloud dashboard mock-up ----------
fig, ax = plt.subplots(figsize=(8, 4)); ax.set_aspect('equal'); ax.set_xlim(0, 10); ax.set_ylim(0, 5); ax.axis("off")
ax.add_patch(FancyBboxPatch((0.2, 0.2), 9.6, 4.6, boxstyle="round,pad=0.02,rounding_size=0.15", fc="#f8fafc", ec="#cbd5e1"))
ax.text(0.6, 4.25, "Atrial fibrillation monitoring", fontsize=14, fontweight="bold", color="#0f172a")
ax.text(0.6, 3.85, "Dashboard (one LED per patient)", fontsize=9, color=GREY)
for x, name, col, txt in [(2.9, "Patient 1", GREEN, "No AF detected"), (7.1, "Patient 2", RED, "Possible AF: alert the clinician")]:
    ax.add_patch(FancyBboxPatch((x - 1.9, 0.7), 3.8, 2.8, boxstyle="round,pad=0.02,rounding_size=0.12", fc="white", ec="#e2e8f0"))
    ax.text(x, 3.1, name, ha="center", fontsize=11, fontweight="bold", color="#0f172a")
    ax.add_patch(Circle((x, 2.1), 0.55, fc=col, ec="none")); ax.text(x, 1.05, txt, ha="center", fontsize=9, color="#334155")
ax.text(9.7, 0.3, "Illustrative mock-up", ha="right", fontsize=7, color="#94a3b8")
fig.tight_layout(); fig.savefig(f"{OUT}/iot_dashboard.png", dpi=170); plt.close(fig)
print("accuracy", acc, cm.tolist())
for n, (_, _, pk, bpm, sd, yv) in cases: print(n, round(bpm), round(sd, 3), round(yv, 3), len(pk))
