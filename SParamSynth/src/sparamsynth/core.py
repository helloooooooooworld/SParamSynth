"""Configuration, generation, and portable dataset export."""

import csv
import json
from pathlib import Path

import numpy as np

PARAMETERS = ("S11", "S21", "S12", "S22")
PROFILES = ("flat", "linear", "peak", "notch")
UNITS = {"Hz": 1.0, "kHz": 1e3, "MHz": 1e6, "GHz": 1e9}


def load_config(path):
    """Read and validate a JSON generation recipe."""
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("config must be a JSON object")
    frequency = config.get("frequency", {})
    if not isinstance(frequency, dict) or frequency.get("unit") not in UNITS:
        raise ValueError("frequency.unit must be Hz, kHz, MHz, or GHz")
    try:
        start = float(frequency["start"])
        stop = float(frequency["stop"])
        points = frequency["points"]
        samples = config["samples"]
        seed = config["seed"]
    except (KeyError, TypeError) as exc:
        raise ValueError(f"missing or invalid required field: {exc}") from exc
    if not np.isfinite([start, stop]).all() or start < 0 or stop <= start:
        raise ValueError("frequency requires finite 0 <= start < stop")
    if type(points) is not int or points < 2 or type(samples) is not int or samples < 1:
        raise ValueError("points must be >= 2 and samples >= 1 integers")
    if type(seed) is not int or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    params = config.get("parameters")
    if not isinstance(params, dict) or set(params) != set(PARAMETERS):
        raise ValueError("parameters must define exactly S11, S21, S12, S22")
    for name, spec in params.items():
        if not isinstance(spec, dict) or spec.get("profile") not in PROFILES:
            raise ValueError(f"{name}.profile must be one of {PROFILES}")
        try:
            lo, hi = float(spec["min_db"]), float(spec["max_db"])
            noise = float(spec.get("noise_db", 0))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{name} requires numeric min_db, max_db, noise_db") from exc
        if not np.isfinite([lo, hi, noise]).all() or lo >= hi or noise < 0:
            raise ValueError(f"{name} requires finite min_db < max_db and noise_db >= 0")
    return config


def generate(config):
    """Return (frequency_hz, complex S array), shape (samples, points, 2, 2)."""
    rng = np.random.default_rng(config["seed"])
    freq = config["frequency"]
    frequency_hz = np.linspace(float(freq["start"]), float(freq["stop"]), freq["points"]) * UNITS[freq["unit"]]
    x = np.linspace(0.0, 1.0, freq["points"])
    result = np.empty((config["samples"], freq["points"], 2, 2), dtype=complex)
    ports = {"S11": (0, 0), "S21": (1, 0), "S12": (0, 1), "S22": (1, 1)}
    for sample in range(config["samples"]):
        for name in PARAMETERS:
            spec = config["parameters"][name]
            lo, hi = float(spec["min_db"]), float(spec["max_db"])
            span = hi - lo
            profile = spec["profile"]
            if profile == "flat":
                y = np.full_like(x, rng.uniform(lo, hi))
            elif profile == "linear":
                y = np.linspace(rng.uniform(lo, hi), rng.uniform(lo, hi), len(x))
            else:
                center = rng.uniform(0.25, 0.75)
                width = rng.uniform(0.08, 0.22)
                bump = np.exp(-0.5 * ((x - center) / width) ** 2)
                depth = rng.uniform(0.5, 1.0) * span
                y = (lo + depth * bump) if profile == "peak" else (hi - depth * bump)
            y = np.clip(y + rng.normal(0, float(spec.get("noise_db", 0)), len(x)), lo, hi)
            # Independent random phase offset and electrical delay per trace.
            phase = rng.uniform(-np.pi, np.pi) - 2 * np.pi * rng.uniform(0, 2) * x
            result[sample, :, *ports[name]] = 10 ** (y / 20) * np.exp(1j * phase)
    return frequency_hz, result


def write_dataset(directory, config, frequency_hz, scattering):
    """Write one long-form CSV, one Touchstone file per sample, and the recipe."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (directory / "dataset.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["sample", "frequency_hz", "parameter", "magnitude_db", "phase_deg", "real", "imag"])
        for sample in range(scattering.shape[0]):
            for point, freq in enumerate(frequency_hz):
                for name, (out_port, in_port) in zip(PARAMETERS, ((0, 0), (1, 0), (0, 1), (1, 1))):
                    value = scattering[sample, point, out_port, in_port]
                    writer.writerow([sample, f"{freq:.12g}", name, f"{20*np.log10(abs(value)):.9g}",
                                     f"{np.angle(value, deg=True):.9g}", f"{value.real:.12g}", f"{value.imag:.12g}"])
            with (directory / f"sample_{sample:04d}.s2p").open("w", encoding="ascii") as touchstone:
                touchstone.write("! Synthetic S parameters; order S11 S21 S12 S22\n# Hz S RI R 50\n")
                for point, freq in enumerate(frequency_hz):
                    values = [scattering[sample, point, o, i] for o, i in ((0, 0), (1, 0), (0, 1), (1, 1))]
                    touchstone.write(" ".join([f"{freq:.12g}"] + [f"{part:.12g}" for v in values for part in (v.real, v.imag)]) + "\n")
