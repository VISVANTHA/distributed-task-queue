"""pylint fixture with intentional violations (Python 3.10)."""

CONFIG_A = "a"
CONFIG_B = "b"


def getUserName(userId):
    temp = "throwaway"
    return f"user_{userId}"


def get_user_age(user_id):
    return 42


def divide_safe(a, b):
    try:
        return a / b
    except:
        return None
