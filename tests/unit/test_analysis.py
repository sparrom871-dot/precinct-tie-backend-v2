import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from pytest import approx

from precinct_ties.analysis import analyze, parse_csv

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


class AnalysisTests(unittest.TestCase):
    def test_observed_statistic_and_repeatability(self):
        contest = parse_csv((EXAMPLES / "synthetic.csv").read_bytes())
        result = analyze(contest, "候選人甲", "候選人乙", simulations=250)
        self.assertEqual(result, analyze(contest, "候選人甲", "候選人乙", simulations=250))
        self.assertEqual(result["total_precincts"], 6)
        self.assertEqual(result["analyzed_precincts"], 5)
        self.assertEqual(len(result["ties"]), 2)
        self.assertEqual(len(result["zero_zero"]), 1)
        self.assertEqual(result["neighbor_mean"], approx(0.1))
        self.assertEqual(result["local_excess"], approx(1.9))
        self.assertEqual(result["tie_rate"], approx(0.4))
        self.assertEqual(result["p_value"], approx((result["exceedances"] + 1) / 251))

    def test_right_tail_reference_preserves_inclusive_p_value(self):
        contest = parse_csv((EXAMPLES / "synthetic.csv").read_bytes())
        draws = np.array([0] * 18 + [19, 30])
        with patch("precinct_ties.analysis._draw_local_statistics", return_value=draws):
            result = analyze(contest, "候選人甲", "候選人乙", simulations=len(draws))

        self.assertEqual(result["right_tail_reference"], approx(1.9))
        self.assertEqual(result["reference_interval"], approx([0.0, 3.0]))
        self.assertEqual(result["local_excess"], approx(result["right_tail_reference"]))
        self.assertEqual(result["exceedances"], 2)
        self.assertEqual(result["p_value"], approx(3 / 21))

    def test_odd_totals_and_fixed_district_margins(self):
        data = b"district,precinct,candidate,votes\nx,1,A,4\nx,1,B,4\ny,1,A,1\ny,1,B,0"
        result = analyze(parse_csv(data), "A", "B", simulations=40)
        self.assertEqual(result["simulation_histogram"], [{"excess": 1.0, "count": 40}])
        self.assertEqual(result["p_value"], approx(1))

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            parse_csv((EXAMPLES / "invalid.csv").read_bytes())
        with self.assertRaises(ValueError):
            parse_csv(b"district,precinct,candidate,votes\nx,1,A,0\nx,1,A,1")
        with self.assertRaises(ValueError):
            parse_csv(b"district,precinct,candidate,votes\nx,1,A,0\nx,1,B,1\nx,2,A,3")


if __name__ == "__main__":
    unittest.main()
