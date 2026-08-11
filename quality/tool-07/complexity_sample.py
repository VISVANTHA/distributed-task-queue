"""Cyclomatic complexity fixture for radon / lizard (Python 3.10)."""


def grade_student(
    score: float,
    is_bonus: bool,
    is_premium: bool,
    attendance: float,
) -> str:
    if score >= 90:
        grade = "A"
    elif score >= 80:
        grade = "B"
    elif score >= 70:
        grade = "C"
    elif score >= 60:
        grade = "D"
    else:
        grade = "F"

    if is_bonus and score < 100:
        grade = f"{grade}+"
    if is_premium and attendance >= 0.9:
        grade = f"{grade} (honors)"
    elif is_premium and attendance < 0.5:
        grade = f"{grade} (probation)"

    if attendance < 0.75 and not is_premium:
        grade = f"{grade} (attendance-warning)"

    return grade
