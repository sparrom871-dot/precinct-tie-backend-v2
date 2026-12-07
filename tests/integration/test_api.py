import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from precinct_ties.analysis import analyze_csv
from precinct_ties.api import app

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


class ApiTests(unittest.TestCase):
    def test_health(self):
        self.assertEqual(TestClient(app).get("/health").json(), {"status": "ok"})

    def test_upload_and_analyze(self):
        data = (EXAMPLES / "synthetic.csv").read_bytes()
        file = {"file": ("synthetic.csv", data, "text/csv")}
        client = TestClient(app)
        candidates = client.post("/candidates", files=file)
        self.assertEqual(candidates.status_code, 200)
        self.assertEqual(candidates.json()["precincts"], 6)
        fields = {"a": "候選人甲", "b": "候選人乙"}
        response = client.post("/predict", files=file, data=fields)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), analyze_csv(data, "候選人甲", "候選人乙"))
        self.assertEqual(client.post("/analyze", files=file, data=fields).json(), response.json())

    def test_bad_upload(self):
        data = (EXAMPLES / "invalid.csv").read_bytes()
        file = {"file": ("invalid.csv", data, "text/csv")}
        client = TestClient(app)
        self.assertEqual(client.post("/candidates", files=file).status_code, 422)
        response = client.post("/predict", files=file, data={"a": "候選人甲", "b": "候選人乙"})
        self.assertEqual(response.status_code, 422)
        self.assertIn("得票數須為非負整數", response.json()["detail"])
