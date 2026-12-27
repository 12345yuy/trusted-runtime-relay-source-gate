"""JSON command-line interface for trusted-runtime relay verdicts."""

import json
import sys
from pathlib import Path

# Support `python3 src/cli.py ...` from the repository root.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.core import evaluate


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        observation = {"direct_probe_status": "invalid"}
    else:
        try:
            with open(args[0], "r", encoding="utf-8") as handle:
                observation = json.load(handle)
        except (OSError, json.JSONDecodeError):
            observation = {"direct_probe_status": "invalid"}

    verdict = evaluate(observation)
    print(json.dumps(verdict, sort_keys=True))
    return verdict["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
