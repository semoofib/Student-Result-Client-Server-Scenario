# Student Result Client-Server System

A complete TCP socket application that allows lecturers to submit student examination results to a central server over a network.  Built in pure Python using the standard-library `socket` module — no third-party packages required.

---

## Project Overview

The Computer Science Department needs to replace the current flash-drive–based result collection process with a secure, network-based solution.  This application provides:

- A **TCP server** that receives, validates, grades, and stores student records.
- A **TCP client** that lets a lecturer enter results and receive instant confirmation.

---

## Objectives

1. Demonstrate TCP client-server communication with Python sockets.
2. Implement robust input validation and error handling.
3. Persist student records permanently in a JSON file.
4. Automate total-score calculation and grade assignment.
5. Support multiple simultaneous clients via threading.

---

## Features

| Feature | Details |
|---|---|
| TCP communication | `socket` library, length-prefixed JSON frames |
| Multi-client support | One daemon thread per client connection |
| Input validation | Client- and server-side checks |
| Grade calculation | Automatic from component scores |
| Duplicate detection | Server rejects repeated Student IDs |
| Persistent storage | `student_results.json` (survives server restart) |
| Server logging | Console output + `server.log` file |
| Search | Look up any student by ID |
| Class average | Calculated on demand from stored records |
| Graceful shutdown | `Ctrl+C` on the server closes cleanly |

---

## Folder Structure

```
Student-Result-Client-Server-Scenario/
│
├── server.py              # TCP server – main entry point
├── client.py              # TCP client – main entry point
├── grading.py             # Grade and total-score logic
├── storage.py             # Thread-safe JSON persistence
├── utils.py               # Validation, socket messaging, display
│
├── student_results.json   # Live results database (auto-created)
├── sample_data.json       # Five pre-built sample records
├── server.log             # Server log file (auto-created at runtime)
└── README.md              # This document
```

---

## Technologies Used

- Python 3.8+ (standard library only)
- `socket` – TCP networking
- `threading` – concurrent client handling
- `json` – serialisation and storage
- `struct` – binary length-prefix framing
- `logging` – server-side audit trail
- `datetime` – timestamping records

---

## Grading Scale

| Total Score | Grade |
|---|---|
| 70 – 100 | A |
| 60 – 69  | B |
| 50 – 59  | C |
| 45 – 49  | D |
| 40 – 44  | E |
|  0 – 39  | F |

Score components:  
- Assignment: 0–20  
- Test: 0–20  
- Exam: 0–60  
- **Total: 0–100** (calculated automatically)

---

## Installation

No external packages are required.

```bash
# Clone / enter the project directory
cd Student-Result-Client-Server-Scenario

# Verify Python version (3.8 or later recommended)
python --version
```

---

## Running the Application

### 1 – Start the Server

Open a terminal and run:

```bash
python server.py
```

Expected output:

```
==================================================
     STUDENT RESULT TCP SERVER
==================================================
[2025-06-01 09:00:00] INFO     Server started on 127.0.0.1:5000
[Server] Listening on 127.0.0.1:5000
[Server] Waiting for connections... (Press Ctrl+C to stop)
```

### 2 – Start the Client

Open a **second** terminal and run:

```bash
python client.py
```

Expected output:

```
==================================================
     STUDENT RESULT CLIENT
==================================================
  Connecting to server at 127.0.0.1:5000...
  Connected successfully.

==================================================
     STUDENT RESULT SUBMISSION CLIENT
==================================================
  1. Submit Student Result
  2. Search Student by ID
  3. View All Records
  4. View Class Average
  5. Exit
==================================================
  Select an option:
```

---

## Client Menu Options

| Option | Action |
|---|---|
| 1 | Enter and submit a student record |
| 2 | Search for a student by ID |
| 3 | Display all stored records |
| 4 | Show the class average score |
| 5 | Disconnect and exit |

---

## Testing Procedure

### Manual test with sample records

Use option **1** on the client to submit the following five records:

| Student ID | Name | Course Code | Assignment | Test | Exam | Expected Total | Expected Grade |
|---|---|---|---|---|---|---|---|
| CSC2025001 | John Doe      | CSC401 | 18 | 17 | 53 | 88 | A |
| CSC2025002 | Jane Smith    | CSC401 | 15 | 14 | 42 | 71 | A |
| CSC2025003 | Alice Johnson | CSC401 | 12 | 11 | 38 | 61 | B |
| CSC2025004 | Bob Williams  | CSC401 | 10 |  9 | 34 | 53 | C |
| CSC2025005 | Carol Davis   | CSC401 |  8 |  7 | 27 | 42 | E |

After submission, use option **3** (View All Records) to confirm all five are stored, then option **4** to verify the class average (≈ 63.0).

---

## Sample Server Output (during a submission)

```
[Server] Client connected: ('127.0.0.1', 52341)
[2025-06-01 09:10:05] INFO     Command 'SUBMIT' from ('127.0.0.1', 52341)
[2025-06-01 09:10:05] INFO     Receiving student record from ('127.0.0.1', 52341)...
[2025-06-01 09:10:05] INFO     Record stored | CSC2025001 | John Doe | Total: 88 | Grade: A
[Server] Record stored successfully. Confirmation sent to ('127.0.0.1', 52341).
```

## Sample Client Output (after a successful submission)

```
  [OK] Result for CSC2025001 stored successfully.
  Total Score : 88/100
  Grade       : A
  Submitted   : 2025-06-01 09:10:05
```

---

## Error Handling

The system handles the following gracefully:

- **Connection refused** – client prints a helpful message and exits.
- **Server not running** – client exits without crashing.
- **Invalid scores** – user is re-prompted until valid input is given.
- **Empty fields** – rejected with an explanatory message.
- **Duplicate Student ID** – server returns an error; record is not stored again.
- **Corrupted JSON file** – storage module falls back to an empty record list.
- **Client disconnects mid-session** – server thread exits cleanly.
- **Ctrl+C on server** – all resources released; `server.log` preserved.

---

## Protocol Design

Messages are exchanged as **length-prefixed JSON frames**:

```
┌─────────────────┬──────────────────────────────────┐
│  4-byte header  │  JSON payload (UTF-8)             │
│  (big-endian    │                                   │
│   uint32 length)│                                   │
└─────────────────┴──────────────────────────────────┘
```

### Client → Server commands

| Command | Payload fields |
|---|---|
| `SUBMIT` | `data`: full student record fields |
| `SEARCH` | `data.student_id` |
| `ALL` | *(none)* |
| `AVERAGE` | *(none)* |
| `EXIT` | *(none)* |

### Server → Client responses

```json
{
  "status":  "success | error | not_found",
  "message": "Human-readable description",
  "record":  { ... },   // present on SUBMIT success
  "records": [ ... ],   // present on SEARCH / ALL
  "count":   5,         // present on ALL / AVERAGE
  "average": 63.0       // present on AVERAGE
}
```

---

## Screenshots (Console)

*Placeholders — replace with actual screenshots during demonstration.*

1. Server started and waiting for connections.
2. Client connected and menu displayed.
3. Successful record submission with grade output.
4. Search result for a specific Student ID.
5. Full list of all submitted records.
6. Class average display.

---

## Author

Department of Computer Science  
TCP Socket Programming Assignment – 2025
