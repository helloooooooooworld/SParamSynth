"""Dataset summaries and compact overview plots."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .core import PARAMETERS


def report(directory, frequency_hz, scattering):
    directory = Path(directory)
    db = 20 * np.log10(np.abs(scattering))
    mapping = {"S11": db[:, :, 0, 0], "S21": db[:, :, 1, 0],
               "S12": db[:, :, 0, 1], "S22": db[:, :, 1, 1]}
    summary = {"samples": int(scattering.shape[0]), "frequency_points": int(len(frequency_hz)),
               "frequency_min_hz": float(frequency_hz[0]), "frequency_max_hz": float(frequency_hz[-1]),
               "parameters": {name: {"min_db": float(a.min()), "max_db": float(a.max()),
                                     "mean_db": float(a.mean()), "std_db": float(a.std()),
                                     "p05_db": float(np.percentile(a, 5)),
                                     "median_db": float(np.median(a)),
                                     "p95_db": float(np.percentile(a, 95))}
                              for name, a in mapping.items()}}
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    fig, axes = plt.subplots(4, 2, figsize=(11, 12), constrained_layout=True)
    ghz = frequency_hz / 1e9
    for row, name in enumerate(PARAMETERS):
        a = mapping[name]
        ax, hist = axes[row]
        for curve in a[:min(len(a), 30)]:
            ax.plot(ghz, curve, color="#277da1", alpha=0.22, linewidth=0.8)
        ax.plot(ghz, np.median(a, axis=0), color="#d1495b", linewidth=1.7, label="median")
        ax.set(xlabel="Frequency (GHz)", ylabel="Magnitude (dB)", title=f"{name}: curves")
        ax.legend(loc="best")
        hist.hist(a.ravel(), bins=30, color="#277da1", edgecolor="white")
        hist.axvline(a.mean(), color="#d1495b", linewidth=1.5, label="mean")
        hist.set(xlabel="Magnitude (dB)", ylabel="Count", title=f"{name}: distribution")
        hist.legend(loc="best")
    fig.suptitle(f"Synthetic S-parameter dataset | {scattering.shape[0]} samples", fontsize=15)
    fig.savefig(directory / "overview.png", dpi=160)
    plt.close(fig)
    return summary
