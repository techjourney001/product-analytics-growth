"""Compare output/ with the version committed to Git, so published figures always match the code.

    python -m src.check_results
"""
from __future__ import annotations

import io
import subprocess
import sys

import pandas as pd

from src.config import OUTPUT_DIR, ROOT


def main() -> None:
    different = []
    for path in sorted(OUTPUT_DIR.glob("*.csv")):
        committed = subprocess.run(["git", "show", f"HEAD:output/{path.name}"], cwd=ROOT, capture_output=True,
                                   check=False)
        if committed.returncode:
            different.append(f"{path.name}: not committed")
            continue
        try:
            pd.testing.assert_frame_equal(pd.read_csv(path), pd.read_csv(io.BytesIO(committed.stdout)),
                                          check_exact=False, atol=0.002, rtol=0.002)
        except AssertionError as error:
            different.append(f"{path.name}: {str(error).splitlines()[0]}")
    print("\n".join(different) or "All result files match the committed version.")
    sys.exit(bool(different))


if __name__ == "__main__":
    main()
