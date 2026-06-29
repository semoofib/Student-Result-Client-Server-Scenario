"""
grading.py - Grade and total score calculation logic.

Score components:
  Assignment : 0–20
  Test       : 0–20
  Exam       : 0–60
  Total      : 0–100

Grading scale:
  70–100 = A
  60–69  = B
  50–59  = C
  45–49  = D
  40–44  = E
   0–39  = F
"""

ASSIGNMENT_MAX = 20
TEST_MAX = 20
EXAM_MAX = 60
TOTAL_MAX = 100

_GRADE_SCALE = [
    (70, 100, "A"),
    (60, 69,  "B"),
    (50, 59,  "C"),
    (45, 49,  "D"),
    (40, 44,  "E"),
    (0,  39,  "F"),
]


def calculate_total(assignment: float, test: float, exam: float) -> float:
    """Return the sum of all three score components."""
    return round(assignment + test + exam, 2)


def calculate_grade(total: float) -> str:
    """Return the letter grade for the given total score."""
    for lower, upper, grade in _GRADE_SCALE:
        if lower <= total <= upper:
            return grade
    return "F"
