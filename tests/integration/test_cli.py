import json
import subprocess
from pathlib import Path

from precinct_ties.analysis import analyze_csv

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


def test_cli_matches_processing():
    # Compare all returned fields, including identifiers and ordering.
    path = EXAMPLES / "synthetic.csv"
    result = subprocess.run(
        ["precinct-ties", str(path), "--a", "候選人甲", "--b", "候選人乙"],
        check=True, capture_output=True, text=True, encoding="utf-8",
    )
    expected = analyze_csv(path.read_bytes(), "候選人甲", "候選人乙")
    assert json.loads(result.stdout) == expected
    assert analyze_csv(path, "候選人甲", "候選人乙") == expected
    with path.open("rb") as file:
        assert analyze_csv(file, "候選人甲", "候選人乙") == expected
