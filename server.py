"""
server.py - TCP server for the Student Result Client-Server System.

Features
--------
* Accepts multiple simultaneous clients (one thread per connection).
* Validates every incoming record before storing it.
* Detects duplicate Student IDs.
* Calculates total score and grade server-side.
* Persists all records to student_results.json.
* Writes detailed logs to server.log and to stdout.
* Handles SUBMIT / SEARCH / ALL / AVERAGE / EXIT commands.

Usage
-----
    python server.py
"""

import logging
import socket
import sys
import threading
from datetime import datetime

import grading
import storage
import utils

HOST = "127.0.0.1"
PORT = 5000


# ── Logging setup ─────────────────────────────────────────────────────────────

def _configure_logging() -> logging.Logger:
    fmt = "[%(asctime)s] %(levelname)-8s %(message)s"
    logging.basicConfig(
        level=logging.INFO,
        format=fmt,
        handlers=[
            logging.FileHandler("server.log", encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    return logging.getLogger("server")


log = _configure_logging()


# ── Command handlers ──────────────────────────────────────────────────────────

def _handle_submit(data: dict, addr: tuple) -> dict:
    """Validate, grade, and persist one student record."""
    # ── Field extraction ──
    student_id   = str(data.get("student_id",   "")).strip()
    student_name = str(data.get("student_name", "")).strip()
    course_code  = str(data.get("course_code",  "")).strip()
    course_title = str(data.get("course_title", "")).strip()

    # ── Validate text fields ──
    for value, validator in [
        (student_id,   utils.validate_student_id),
        (student_name, utils.validate_name),
        (course_code,  utils.validate_course_code),
        (course_title, utils.validate_course_title),
    ]:
        ok, err = validator(value)
        if not ok:
            return {"status": "error", "message": err}

    # ── Validate scores ──
    assignment_score, err = utils.validate_score(
        data.get("assignment_score"), "Assignment score", utils.ASSIGNMENT_MAX
    )
    if err:
        return {"status": "error", "message": err}

    test_score, err = utils.validate_score(
        data.get("test_score"), "Test score", utils.TEST_MAX
    )
    if err:
        return {"status": "error", "message": err}

    exam_score, err = utils.validate_score(
        data.get("exam_score"), "Exam score", utils.EXAM_MAX
    )
    if err:
        return {"status": "error", "message": err}

    # ── Duplicate check ──
    if storage.student_id_exists(student_id):
        return {
            "status": "error",
            "message": f"Student ID {student_id} already exists in the database.",
        }

    # ── Compute grade ──
    total = grading.calculate_total(assignment_score, test_score, exam_score)
    grade = grading.calculate_grade(total)

    record = {
        "student_id":       student_id,
        "student_name":     student_name,
        "course_code":      course_code,
        "course_title":     course_title,
        "assignment_score": assignment_score,
        "test_score":       test_score,
        "exam_score":       exam_score,
        "total_score":      total,
        "grade":            grade,
        "date_submitted":   datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    storage.save_record(record)
    log.info(
        "Record stored | %s | %s | Total: %s | Grade: %s | from %s",
        student_id, student_name, total, grade, addr,
    )

    return {
        "status":  "success",
        "message": f"Result for {student_id} stored successfully.",
        "record":  record,
    }


def _handle_search(data: dict) -> dict:
    student_id = str(data.get("student_id", "")).strip()
    if not student_id:
        return {"status": "error", "message": "Student ID is required for search."}

    records = storage.find_by_id(student_id)
    if not records:
        return {
            "status":  "not_found",
            "message": f"No record found for Student ID: {student_id}",
        }
    return {"status": "success", "records": records}


def _handle_all() -> dict:
    records = storage.get_all_records()
    return {"status": "success", "records": records, "count": len(records)}


def _handle_average() -> dict:
    average = storage.calculate_class_average()
    count   = len(storage.get_all_records())
    return {"status": "success", "average": average, "count": count}


# ── Client thread ─────────────────────────────────────────────────────────────

def _handle_client(conn: socket.socket, addr: tuple) -> None:
    """Serve one connected client until it sends EXIT or disconnects."""
    log.info("Client connected: %s", addr)
    print(f"\n[Server] Client connected: {addr}")

    try:
        while True:
            message = utils.receive_message(conn)
            if message is None:
                log.info("Client disconnected: %s", addr)
                break

            command = str(message.get("command", "")).upper()
            log.info("Command '%s' from %s", command, addr)

            if command == "SUBMIT":
                log.info("Receiving student record from %s...", addr)
                response = _handle_submit(message.get("data", {}), addr)

            elif command == "SEARCH":
                response = _handle_search(message.get("data", {}))

            elif command == "ALL":
                response = _handle_all()

            elif command == "AVERAGE":
                response = _handle_average()

            elif command == "EXIT":
                utils.send_message(conn, {"status": "success", "message": "Goodbye!"})
                log.info("Client %s sent EXIT.", addr)
                break

            else:
                response = {
                    "status":  "error",
                    "message": f"Unknown command: {command}",
                }

            utils.send_message(conn, response)

            if response.get("status") == "success" and command == "SUBMIT":
                log.info("Confirmation sent to %s.", addr)
                print(f"[Server] Record stored successfully. Confirmation sent to {addr}.")

    except (ConnectionResetError, BrokenPipeError):
        log.warning("Connection lost unexpectedly: %s", addr)
    except Exception as exc:
        log.error("Unexpected error with client %s: %s", addr, exc)
    finally:
        conn.close()
        log.info("Connection closed: %s", addr)


# ── Server entry point ────────────────────────────────────────────────────────

def start_server() -> None:
    """Bind, listen, and dispatch client connections to handler threads."""
    storage.initialise_store()

    banner = (
        "\n"
        "=" * 50 + "\n"
        "     STUDENT RESULT TCP SERVER\n"
        "=" * 50
    )
    print(banner)

    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    try:
        server_sock.bind((HOST, PORT))
        server_sock.listen(10)
        log.info("Server started on %s:%d", HOST, PORT)
        print(f"[Server] Listening on {HOST}:{PORT}")
        print("[Server] Waiting for connections... (Press Ctrl+C to stop)\n")

        while True:
            conn, addr = server_sock.accept()
            thread = threading.Thread(
                target=_handle_client, args=(conn, addr), daemon=True
            )
            thread.start()

    except KeyboardInterrupt:
        print("\n[Server] Shutting down gracefully...")
        log.info("Server stopped by user (KeyboardInterrupt).")
    except OSError as exc:
        log.error("Socket error: %s", exc)
        print(f"[Server] Fatal error: {exc}")
        sys.exit(1)
    finally:
        server_sock.close()
        print("[Server] Server stopped.")


if __name__ == "__main__":
    start_server()
