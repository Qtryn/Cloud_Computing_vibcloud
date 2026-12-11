"""Check an approved recording index using the training pipeline's exact gates."""

import argparse
import json
from pathlib import Path

from ml.prepare import prepare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path)
    parser.add_argument("--allow-synthetic", action="store_true")
    args = parser.parse_args()
    try:
        data = prepare(args.index, allow_synthetic=args.allow_synthetic)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Validation failed: {error}\n")
    print(json.dumps({"dataset_kind": data["dataset_kind"].item(), "windows": {
        key: len(data[key]) for key in ("train_normal", "calibration_normal", "qualification", "holdout")
    }}, indent=2))


if __name__ == "__main__":
    main()
