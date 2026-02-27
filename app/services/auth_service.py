from typing import Dict
from app.core.security import hash_password, verify_password

# Fake in-memory DB (for now)
_fake_users: Dict[str, dict] = {}

def register_user(email: str, password: str, role: str) -> dict:
    if email in _fake_users:
        raise ValueError("User already exists")

    user = {
        "id": len(_fake_users) + 1,
        "email": email,
        "hashed_password": hash_password(password),
        "role": role,
    }
    _fake_users[email] = user
    return user

def authenticate_user(email: str, password: str) -> dict | None:
    user = _fake_users.get(email)
    if not user:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    return user