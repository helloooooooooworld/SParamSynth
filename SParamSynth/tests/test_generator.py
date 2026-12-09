import csv
import json
from pathlib import Path

import numpy as np
import pytest

from sparamsynth import generate, load_config, write_dataset
from sparamsynth.report import report


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "flat_ranges.json"


def test_reproducible_ranges_and_exports(tmp_path):
    config = load_config(EXAMPLE)
    freq, s = generate(config)
    freq2, s2 = generate(config)
    assert np.array_equal(freq, freq2)
    assert np.array_equal(s, s2)
    assert s.shape == (12, 61, 2, 2)
    for name, (o, i) in {"S11": (0, 0), "S21": (1, 0), "S12": (0, 1), "S22": (1, 1)}.items():
        db = 20 * np.log10(np.abs(s[:, :, o, i]))
        assert db.min() >= config["parameters"][name]["min_db"] - 1e-10
        assert db.max() <= config["parameters"][name]["max_db"] + 1e-10
    write_dataset(tmp_path, config, freq, s)
    summary = report(tmp_path, freq, s)
    assert summary["samples"] == 12
    assert (tmp_path / "overview.png").stat().st_size > 1000
    assert len(list(tmp_path.glob("*.s2p"))) == 12
    with (tmp_path / "dataset.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 12 * 61 * 4
    first = (tmp_path / "sample_0000.s2p").read_text().splitlines()[2].split()
    assert float(first[0]) == freq[0]
    assert complex(float(first[1]), float(first[2])) == pytest.approx(s[0, 0, 0, 0], rel=1e-10)


def test_rejects_invalid_configuration(tmp_path):
    config = json.loads(EXAMPLE.read_text())
    config["parameters"]["S21"]["min_db"] = 3
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError, match="min_db"):
        load_config(path)
