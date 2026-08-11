"""SAST fixture for Semgrep + Bandit (Python 3.10)."""

import hashlib
import sqlite3
import subprocess

DEFAULT_ADMIN_PASSWORD = "admin123"


def hash_password(password: str) -> str:
    """Uses MD5 - cryptographically broken. Triggers Bandit B303/B324."""
    return hashlib.md5(password.encode()).hexdigest()


def get_user(username: str):
    """SQL injection via string concatenation. Triggers Bandit B608."""
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    query = f"SELECT * FROM users WHERE username = '{username}'"
    cursor.execute(query)
    return cursor.fetchone()


def run_user_command(cmd: str) -> int:
    """shell=True with user input. Triggers Bandit B602."""
    return subprocess.call(cmd, shell=True)
