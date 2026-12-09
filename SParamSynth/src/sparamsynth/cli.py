"""Command-line interface."""

import argparse
from pathlib import Path

from .core import generate, load_config, write_dataset
from .report import report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate and inspect synthetic two-port S-parameter datasets")
    parser.add_argument("config", type=Path, help="JSON generation recipe")
    parser.add_argument("--output", type=Path, required=True, help="output directory")
    args = parser.parse_args(argv)
    config = load_config(args.config)
    frequency_hz, scattering = generate(config)
    write_dataset(args.output, config, frequency_hz, scattering)
    report(args.output, frequency_hz, scattering)
    print(f"Wrote {scattering.shape[0]} samples to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
