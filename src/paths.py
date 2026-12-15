"""Project paths, resolved from this file so scripts work from any directory."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
SOURCES_FILE = CONFIG_DIR / "sources.json"
TAXONOMY_FILE = CONFIG_DIR / "taxonomy.json"
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
EVAL_FILE = ROOT / "data" / "eval_sentences.json"
REPORTS_DIR = ROOT / "reports"
