import numpy as np
from simulator import FS

NODE_FEATURES = ["mean", "std", "max", "min", "range", "jerk", "dom_freq", "energy"]


def node_features(sig):
    centered = sig - sig.mean()
    spectrum = np.abs(np.fft.rfft(centered))
    freqs = np.fft.rfftfreq(len(sig), 1 / FS)
    dom = freqs[1:][np.argmax(spectrum[1:])]
    return [
        sig.mean(),
        sig.std(),
        sig.max(),
        sig.min(),
        sig.max() - sig.min(),
        np.abs(np.diff(sig)).mean(),
        dom,
        float(np.mean(centered ** 2)),
    ]


def feature_names():
    names = []
    for node in ("wrist", "pendant"):
        names += [f"{node}_{f}" for f in NODE_FEATURES]
    names.append("hr")
    names.append("node_energy_ratio")
    return names


def window_features(window):
    w = node_features(window["wrist"])
    p = node_features(window["pendant"])
    ratio = (p[-1] + 1e-6) / (w[-1] + 1e-6)
    return w + p + [window["hr"], ratio]


def build_matrix(windows):
    return np.array([window_features(w) for w in windows])
