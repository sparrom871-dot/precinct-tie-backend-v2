"""HTTP interfaces for the Streamlit frontend."""
from importlib.metadata import version

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from .analysis import analyze_csv, parse_csv

app = FastAPI(title="投開票所同票分析", version=version("precinct-tie-analysis"))
MAX_BYTES = 5 * 1024 * 1024


def _read(file: UploadFile) -> bytes:
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "CSV 不可超過 5 MiB。")
    return data


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/candidates")
def candidates(file: UploadFile = File(...)):
    try:
        contest = parse_csv(_read(file))
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return {"candidates": contest.candidates, "precincts": len(contest.precincts)}


@app.post("/analyze", include_in_schema=False)
@app.post("/predict")
def run_analysis(file: UploadFile = File(...), a: str = Form(...), b: str = Form(...)):
    try:
        return analyze_csv(_read(file), a, b)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
