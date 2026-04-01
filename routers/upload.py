import os
import shutil
import threading
import logging
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse

from config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

DATA_DIR = settings.data_dir

ALLOWED_CSV_NAMES = {"cities", "homes", "zillow"}
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}

# Track pipeline status in memory
_pipeline_status = {"running": False, "last_run": None, "last_error": None, "log": []}


def _log(msg: str):
    logger.info(msg)
    _pipeline_status["log"].append(msg)
    if len(_pipeline_status["log"]) > 200:
        _pipeline_status["log"] = _pipeline_status["log"][-200:]


def _run_pipeline():
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

    _pipeline_status["running"] = True
    _pipeline_status["log"] = []
    _pipeline_status["last_error"] = None

    from datetime import datetime
    _pipeline_status["last_run"] = datetime.utcnow().isoformat()

    steps = [
        ("Initializing database", _init_db),
        ("Loading CSV data", _run_csv),
        ("Loading XLSX lending data", _run_xlsx),
        ("Fetching FMP company data", _run_fmp),
        ("Ingesting RSS feeds", _run_rss),
        ("Scraping JLL insights", _run_jll),
        ("Scraping Altus Group insights", _run_altus),
        ("Cleaning articles", _run_clean),
        ("Extracting entities", _run_entities),
        ("Classifying articles", _run_classify),
        ("Summarizing articles", _run_summarize),
        ("Linking entities", _run_link),
        ("Generating insights", _run_insights),
    ]

    for step_name, fn in steps:
        try:
            _log(f"[START] {step_name}...")
            fn()
            _log(f"[DONE]  {step_name}")
        except Exception as e:
            msg = f"[ERROR] {step_name}: {e}"
            _log(msg)
            _pipeline_status["last_error"] = msg
            logger.error(msg, exc_info=True)

    _pipeline_status["running"] = False
    _log("Pipeline complete.")


def _init_db():
    from database import init_db
    init_db()

def _run_csv():
    from ingestion.csv_loader import run
    run()

def _run_xlsx():
    from ingestion.xlsx_loader import run
    run()

def _run_fmp():
    from ingestion.fmp_api import run
    run()

def _run_rss():
    from ingestion.rss_ingest import run
    run()

def _run_jll():
    from ingestion.scraper_jll import run
    run()

def _run_altus():
    from ingestion.scraper_altus import run
    run()

def _run_clean():
    from processing.cleaner import run
    run()

def _run_entities():
    from processing.entity_extractor import run
    run()

def _run_classify():
    from processing.classifier import run
    run()

def _run_summarize():
    from processing.summarizer import run
    run()

def _run_link():
    from processing.linker import run
    run()

def _run_insights():
    from processing.insight_generator import run
    run()


# ── Upload endpoints ──────────────────────────────────────────────────────────

@router.post("/upload/file")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a CSV or XLSX data file.
    Filename must be one of: cities.csv, homes.csv, zillow.csv, cre_lending.xlsx
    """
    filename = file.filename or ""
    name, ext = os.path.splitext(filename.lower())
    ext = ext.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: .csv, .xlsx"
        )

    # Normalize filename
    if ext == ".csv" and name not in ALLOWED_CSV_NAMES:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown CSV file '{filename}'. Must be one of: cities.csv, homes.csv, zillow.csv"
        )
    if ext in (".xlsx", ".xls"):
        # Accept any xlsx — save as cre_lending.xlsx
        filename = "cre_lending.xlsx"

    dest_path = os.path.join(DATA_DIR, filename)
    os.makedirs(DATA_DIR, exist_ok=True)

    with open(dest_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    size_kb = round(os.path.getsize(dest_path) / 1024, 1)
    return {"status": "uploaded", "filename": filename, "size_kb": size_kb, "path": dest_path}


@router.get("/upload/files")
def list_uploaded_files():
    """List data files currently in the data directory."""
    if not os.path.exists(DATA_DIR):
        return []

    files = []
    for fname in os.listdir(DATA_DIR):
        fpath = os.path.join(DATA_DIR, fname)
        if os.path.isfile(fpath) and not fname.startswith("."):
            files.append({
                "filename": fname,
                "size_kb": round(os.path.getsize(fpath) / 1024, 1),
            })
    return files


@router.post("/pipeline/run")
def trigger_pipeline():
    """Trigger the full ingestion + processing pipeline in background."""
    if _pipeline_status["running"]:
        raise HTTPException(status_code=409, detail="Pipeline is already running")

    t = threading.Thread(target=_run_pipeline, daemon=True)
    t.start()
    return {"status": "started", "message": "Pipeline is running in the background"}


@router.get("/pipeline/status")
def get_pipeline_status():
    """Get current pipeline status and recent log lines."""
    return {
        "running": _pipeline_status["running"],
        "last_run": _pipeline_status["last_run"],
        "last_error": _pipeline_status["last_error"],
        "log": _pipeline_status["log"][-50:],  # last 50 lines
    }
