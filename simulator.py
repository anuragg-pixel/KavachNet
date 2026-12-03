import numpy as np

FS = 50
WINDOW_SEC = 2
N = FS * WINDOW_SEC
T = np.arange(N) / FS
CLASSES = ["walk", "run", "fall", "struggle", "panic"]


def smooth(x, k=5):
    kernel = np.ones(k) / k
    return np.convolve(x, kernel, mode="same")


def wrist_signal(label, rng, amp):
    phase = rng.uniform(0, 2 * np.pi)
    if label == "walk":
        sig = 1 + 0.25 * amp * np.sin(2 * np.pi * rng.uniform(1.5, 2.1) * T + phase)
        sig += rng.normal(0, 0.05, N)
    elif label == "run":
        sig = 1 + 0.9 * amp * np.sin(2 * np.pi * rng.uniform(2.5, 3.2) * T + phase)
        sig += rng.normal(0, 0.15, N)
    elif label == "fall":
        sig = 1 + 0.2 * amp * np.sin(2 * np.pi * 1.8 * T + phase) + rng.normal(0, 0.04, N)
        t0 = rng.integers(20, N - 40)
        sig[t0:t0 + 10] = rng.uniform(0.1, 0.4)
        sig[t0 + 10:t0 + 14] = rng.uniform(2.5, 4.0) * amp
        sig[t0 + 14:] = 1 + rng.normal(0, 0.02, N - t0 - 14)
    elif label == "struggle":
        sig = 1 + smooth(rng.normal(0, 1.1 * amp, N), 4)
        bursts = rng.integers(2, 5)
        for _ in range(bursts):
            b = rng.integers(0, N - 12)
            sig[b:b + 12] += rng.uniform(-1.5, 1.5) * amp
    else:
        sig = 1 + rng.normal(0, 0.03, N)
    return sig


def pendant_signal(wrist, label, rng):
    scale = 1.0 if label == "fall" else rng.uniform(0.4, 0.7)
    sig = 1 + (wrist - 1) * scale + rng.normal(0, 0.03, N)
    return sig


def heart_rate(label, rng, offset):
    base = {"walk": 85, "run": 140, "fall": 100, "struggle": 125, "panic": 130}[label]
    spread = {"walk": 8, "run": 12, "fall": 15, "struggle": 15, "panic": 12}[label]
    return base + offset + rng.normal(0, spread)


def make_window(label, rng):
    amp = rng.uniform(0.8, 1.2)
    offset = rng.normal(0, 6)
    wrist = wrist_signal(label, rng, amp)
    pendant = pendant_signal(wrist, label, rng)
    hr = heart_rate(label, rng, offset)
    return {"wrist": wrist, "pendant": pendant, "hr": hr}


def make_dataset(per_class, seed):
    rng = np.random.default_rng(seed)
    windows, labels = [], []
    for idx, label in enumerate(CLASSES):
        for _ in range(per_class):
            windows.append(make_window(label, rng))
            labels.append(idx)
    return windows, np.array(labels)
