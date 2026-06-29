"""
client.py - TCP client for the Student Result Client-Server System.

Features
--------
* Connects to the server over TCP.
* Allows a lecturer to enter and submit student result records.
* Supports searching, listing all records, and viewing the class average.
* Validates all input locally before sending.
* Displays the server's confirmation messages.
* Allows multiple submissions without restarting.

Usage
-----
    python client.py
"""

import socket
import sys
from typing import Optional

import utils

HOST = "127.0.0.1"
PORT = 5000


# ── Input helpers ─────────────────────────────────────────────────────────────

def _prompt(label: str) -> str:
    """Prompt for a non-empty string; re-ask until the user provides one."""
    while True:
        value = input(label).strip()
        if value:
            return value
        print("  [!] This field cannot be empty. Please try again.")


def _prompt_score(label: str, max_score: float) -> float:
    """Prompt for a numeric score in [0, max_score]; re-ask on bad input."""
    while True:
        raw = input(label).strip()
        score, err = utils.validate_score(raw, label.strip(": "), max_score)
        if err:
            print(f"  [!] {err}")
        else:
            return score


# ── Record collection ─────────────────────────────────────────────────────────

def _collect_record() -> dict:
    """Interactively collect all fields for one student record."""
    print("\n" + "-" * 50)
    print("  ENTER STUDENT RECORD DETAILS")
    print("-" * 50)

    student_id   = _prompt("  Student ID        : ")
    student_name = _prompt("  Student Name      : ")
    course_code  = _prompt("  Course Code       : ")
    course_title = _prompt("  Course Title      : ")

    print("\n  Score Entry  (maximums shown):")
    assignment_score = _prompt_score("  Assignment  (0–20): ", utils.ASSIGNMENT_MAX)
    test_score       = _prompt_score("  Test        (0–20): ", utils.TEST_MAX)
    exam_score       = _prompt_score("  Exam        (0–60): ", utils.EXAM_MAX)

    return {
        "student_id":       student_id,
        "student_name":     student_name,
        "course_code":      course_code,
        "course_title":     course_title,
        "assignment_score": assignment_score,
        "test_score":       test_score,
        "exam_score":       exam_score,
    }


# ── Menu actions ──────────────────────────────────────────────────────────────

def _action_submit(sock: socket.socket) -> bool:
    """Collect a record, send it, and display the server's response."""
    try:
        record = _collect_record()
    except KeyboardInterrupt:
        print("\n  [!] Input cancelled.")
        return True

    utils.send_message(sock, {"command": "SUBMIT", "data": record})
    response = utils.receive_message(sock)
    if response is None:
        print("\n  [!] Lost connection to server.")
        return False

    if response["status"] == "success":
        stored = response.get("record", {})
        print(f"\n  [OK] {response.get('message', 'Success')}")
        print(f"  Total Score : {stored.get('total_score', 'N/A')}/100")
        print(f"  Grade       : {stored.get('grade',       'N/A')}")
        print(f"  Submitted   : {stored.get('date_submitted', 'N/A')}")
    else:
        print(f"\n  [ERROR] {response.get('message', 'Unknown error.')}")

    return True


def _action_search(sock: socket.socket) -> bool:
    """Search for a student record by ID and display results."""
    print("\n" + "-" * 50)
    student_id = input("  Enter Student ID to search: ").strip()
    if not student_id:
        print("  [!] Student ID cannot be empty.")
        return True

    utils.send_message(sock, {"command": "SEARCH", "data": {"student_id": student_id}})
    response = utils.receive_message(sock)
    if response is None:
        print("\n  [!] Lost connection to server.")
        return False

    if response["status"] == "success":
        records = response.get("records", [])
        print(f"\n  Found {len(records)} record(s):\n")
        for r in records:
            print(utils.format_record_display(r))
    else:
        print(f"\n  {response.get('message', 'Not found.')}")

    return True


def _action_view_all(sock: socket.socket) -> bool:
    """Request and display all stored student records."""
    utils.send_message(sock, {"command": "ALL"})
    response = utils.receive_message(sock)
    if response is None:
        print("\n  [!] Lost connection to server.")
        return False

    records = response.get("records", [])
    if not records:
        print("\n  No records found in the database.")
    else:
        print(f"\n  Total records: {response.get('count', 0)}\n")
        for r in records:
            print(utils.format_record_display(r))

    return True


def _action_class_average(sock: socket.socket) -> bool:
    """Request and display the class average score."""
    utils.send_message(sock, {"command": "AVERAGE"})
    response = utils.receive_message(sock)
    if response is None:
        print("\n  [!] Lost connection to server.")
        return False

    print(f"\n  Class Statistics")
    print(f"  ----------------")
    print(f"  Total Students : {response.get('count',   0)}")
    print(f"  Class Average  : {response.get('average', 0.0)}/100")

    return True


# ── Menu display ──────────────────────────────────────────────────────────────

def _print_menu() -> None:
    print("\n" + "=" * 50)
    print("     STUDENT RESULT SUBMISSION CLIENT")
    print("=" * 50)
    print("  1. Submit Student Result")
    print("  2. Search Student by ID")
    print("  3. View All Records")
    print("  4. View Class Average")
    print("  5. Exit")
    print("=" * 50)


# ── Main loop ─────────────────────────────────────────────────────────────────

def run_client() -> None:
    """Connect to the server and drive the interactive menu."""
    print("\n" + "=" * 50)
    print("     STUDENT RESULT CLIENT")
    print("=" * 50)
    print(f"  Connecting to server at {HOST}:{PORT}...")

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((HOST, PORT))
        print("  Connected successfully.\n")
    except ConnectionRefusedError:
        print(
            f"\n  [ERROR] Connection refused. "
            f"Please ensure the server is running on {HOST}:{PORT}."
        )
        sys.exit(1)
    except OSError as exc:
        print(f"\n  [ERROR] Network error: {exc}")
        sys.exit(1)

    _ACTIONS = {
        "1": _action_submit,
        "2": _action_search,
        "3": _action_view_all,
        "4": _action_class_average,
    }

    try:
        while True:
            _print_menu()
            choice = input("  Select an option: ").strip()

            if choice in _ACTIONS:
                keep_running = _ACTIONS[choice](sock)
                if not keep_running:
                    break
            elif choice == "5":
                utils.send_message(sock, {"command": "EXIT"})
                utils.receive_message(sock)
                print("\n  Disconnected from server. Goodbye!")
                break
            else:
                print("  [!] Invalid option. Please select 1–5.")

    except KeyboardInterrupt:
        print("\n\n  [!] Interrupted. Closing connection...")
    except (ConnectionResetError, BrokenPipeError):
        print("\n  [!] Connection to server was lost unexpectedly.")
    finally:
        sock.close()


if __name__ == "__main__":
    run_client()
