

import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from quality_checks import DATASET_DIR, DEFAULT_INPUT, DEFAULT_OUTPUT, run_checks

app = FastAPI(title="Data Quality Checks API", version="1.0.0")


class RunRequest(BaseModel):
    input_file: str = os.path.basename(DEFAULT_INPUT)
    output_file: str = os.path.basename(DEFAULT_OUTPUT)


def _dataset_path(file_name: str) -> str:
    """Only allow plain .xlsx file names inside dataset/ (no folders, no ../)."""
    if os.path.basename(file_name) != file_name or not file_name.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail=f"Invalid file name: {file_name}")
    return os.path.join(DATASET_DIR, file_name)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/run-checks")
def run(request: RunRequest | None = None):
    request = request or RunRequest()
    input_path = _dataset_path(request.input_file)
    output_path = _dataset_path(request.output_file)

    if not os.path.exists(input_path):
        raise HTTPException(status_code=404, detail=f"Input file not found: {request.input_file}")
    if input_path == output_path:
        raise HTTPException(status_code=400, detail="Output file must differ from input file")

    try:
        return run_checks(input_path, output_path)
    except KeyError as err:
        raise HTTPException(status_code=422, detail=f"Input file is missing column {err}") from err
