"""
storage.py - Persistent JSON storage for student records.

All public functions are thread-safe via a module-level Lock.
"""

import json
import os
import threading
from typing import List, Optional

RESULTS_FILE = "student_results.json"

_lock = threading.Lock()


# ── Internal helpers ──────────────────────────────────────────────────────────

def _load() -> List[dict]:
    """Read and return all records from disk (caller must hold _lock)."""
    if not os.path.exists(RESULTS_FILE):
        return []
    try:
        with open(RESULTS_FILE, "r", encoding="utf-8") as fh:
            content = fh.read().strip()
            if not content:
                return []
            return json.loads(content)
    except (json.JSONDecodeError, IOError) as exc:
        print(f"[Storage] Warning – could not read {RESULTS_FILE}: {exc}")
        return []


def _write(records: List[dict]) -> None:
    """Overwrite the results file with *records* (caller must hold _lock)."""
    with open(RESULTS_FILE, "w", encoding="utf-8") as fh:
        json.dump(records, fh, indent=4, ensure_ascii=False)


# ── Public API ────────────────────────────────────────────────────────────────

def save_record(record: dict) -> None:
    """Append *record* to the persistent JSON store."""
    with _lock:
        records = _load()
        records.append(record)
        _write(records)


def get_all_records() -> List[dict]:
    """Return a copy of every stored record."""
    with _lock:
        return list(_load())


def find_by_id(student_id: str) -> List[dict]:
    """Return all records matching *student_id* (case-insensitive)."""
    sid = student_id.strip().upper()
    with _lock:
        return [r for r in _load() if r.get("student_id", "").upper() == sid]


def student_id_exists(student_id: str) -> bool:
    """Return True if a record with *student_id* already exists."""
    sid = student_id.strip().upper()
    with _lock:
        return any(r.get("student_id", "").upper() == sid for r in _load())


def calculate_class_average() -> float:
    """Return the mean total score across all stored records (0.0 if none)."""
    with _lock:
        records = _load()
    if not records:
        return 0.0
    return round(sum(r.get("total_score", 0) for r in records) / len(records), 2)


def initialise_store() -> None:
    """Create an empty results file if it does not yet exist."""
    with _lock:
        if not os.path.exists(RESULTS_FILE):
            _write([])
