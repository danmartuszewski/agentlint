"""Rebuild src/tide/tables/constants.json from the survey file."""

import json
import sys
from pathlib import Path

TARGET = Path(__file__).parent.parent / "src/tide/tables/constants.json"


def main() -> None:
    survey = json.loads(Path(sys.argv[1]).read_text())
    TARGET.write_text(json.dumps(survey["harbours"], indent=2) + "\n")
    print(f"wrote {TARGET}")


if __name__ == "__main__":
    main()
