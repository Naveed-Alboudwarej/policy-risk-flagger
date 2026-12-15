"""Project paths, resolved from this file so scripts work from any directory."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
SOURCES_FILE = CONFIG_DIR / "sources.json"
TAXONOMY_FILE = CONFIG_DIR / "taxonomy.json"
# Frozen first version, written before any sentence was labelled.
TAXONOMY_V1_FILE = CONFIG_DIR / "taxonomy_v1.json"
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
EVAL_FILE = ROOT / "data" / "eval_sentences.json"
DEV_FILE = ROOT / "data" / "dev_sentences.json"
HOLDOUT_FILE = ROOT / "data" / "holdout_sentences.json"
REPORTS_DIR = ROOT / "reports"
