"""
utils.py - Shared utilities: input validation, socket messaging, display formatting.
"""

import json
import struct
import socket
from typing import Any, Optional, Tuple

import grading

# ── Score limits (re-exported for convenience) ────────────────────────────────
ASSIGNMENT_MAX = grading.ASSIGNMENT_MAX
TEST_MAX = grading.TEST_MAX
EXAM_MAX = grading.EXAM_MAX


# ── Validation helpers ────────────────────────────────────────────────────────

def validate_student_id(student_id: str) -> Tuple[bool, Optional[str]]:
    if not student_id or not student_id.strip():
        return False, "Student ID cannot be empty."
    return True, None


def validate_name(name: str) -> Tuple[bool, Optional[str]]:
    if not name or not name.strip():
        return False, "Student name cannot be blank."
    return True, None


def validate_course_code(code: str) -> Tuple[bool, Optional[str]]:
    if not code or not code.strip():
        return False, "Course code cannot be empty."
    return True, None


def validate_course_title(title: str) -> Tuple[bool, Optional[str]]:
    if not title or not title.strip():
        return False, "Course title cannot be empty."
    return True, None


def validate_score(
    value: Any, field_name: str, max_score: float
) -> Tuple[Optional[float], Optional[str]]:
    """
    Parse and validate a numeric score.

    Returns (score, None) on success, (None, error_message) on failure.
    """
    try:
        score = float(value)
    except (ValueError, TypeError):
        return None, f"{field_name} must be a numeric value."
    if score < 0 or score > max_score:
        return None, f"{field_name} must be between 0 and {max_score}."
    return score, None


# ── Socket messaging (length-prefixed JSON frames) ────────────────────────────

def send_message(sock: socket.socket, data: dict) -> None:
    """
    Serialise *data* to JSON and send it over *sock* with a 4-byte big-endian
    length prefix so the receiver knows exactly how many bytes to read.
    """
    payload = json.dumps(data).encode("utf-8")
    header = struct.pack("!I", len(payload))
    sock.sendall(header + payload)


def receive_message(sock: socket.socket) -> Optional[dict]:
    """
    Read one length-prefixed JSON message from *sock*.

    Returns the parsed dict, or None if the connection was closed cleanly.
    Raises OSError / json.JSONDecodeError on protocol errors.
    """
    raw_header = _recv_exact(sock, 4)
    if raw_header is None:
        return None
    (length,) = struct.unpack("!I", raw_header)
    raw_payload = _recv_exact(sock, length)
    if raw_payload is None:
        return None
    return json.loads(raw_payload.decode("utf-8"))


def _recv_exact(sock: socket.socket, n: int) -> Optional[bytes]:
    """Read exactly *n* bytes, blocking until they arrive or the peer closes."""
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf


# ── Display helpers ───────────────────────────────────────────────────────────

_DIVIDER = "=" * 50


def format_record_display(record: dict) -> str:
    """Return a formatted multi-line string for one student record."""
    lines = [
        _DIVIDER,
        f"  Student ID    : {record.get('student_id',      'N/A')}",
        f"  Name          : {record.get('student_name',    'N/A')}",
        f"  Course Code   : {record.get('course_code',     'N/A')}",
        f"  Course Title  : {record.get('course_title',    'N/A')}",
        f"  Assignment    : {record.get('assignment_score', 0)}/20",
        f"  Test          : {record.get('test_score',       0)}/20",
        f"  Exam          : {record.get('exam_score',       0)}/60",
        f"  Total         : {record.get('total_score',      0)}/100",
        f"  Grade         : {record.get('grade',           'N/A')}",
        f"  Date Submitted: {record.get('date_submitted',  'N/A')}",
        _DIVIDER,
    ]
    return "\n".join(lines)
