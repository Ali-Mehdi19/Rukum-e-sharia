"""Authentication and password hashing utilities for Rukum Sharia."""

from __future__ import annotations

import hashlib
import hmac
import os
import re


PBKDF2_ITERATIONS = 120_000


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    """Hash a password with PBKDF2-HMAC-SHA256 and a random hex salt."""
    if not salt:
        salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    return dk.hex(), salt


def verify_password(password: str, expected_hash: str, salt: str) -> bool:
    """Constant-time verification of a password against stored hash and salt."""
    computed, _ = hash_password(password, salt)
    return hmac.compare_digest(computed, expected_hash)


def validate_registration_input(
    username: str,
    email: str,
    full_name: str,
    password: str,
    confirm_password: str,
) -> str | None:
    """Return an error message if registration fields are invalid, else None."""
    u = username.strip()
    e = email.strip()
    f = full_name.strip()
    if len(u) < 3 or not re.match(r"^[A-Za-z0-9_.-]+$", u):
        return "Username must be at least 3 characters (letters, numbers, _, ., -)."
    if "@" not in e or "." not in e.split("@")[-1]:
        return "Please enter a valid email address."
    if len(f) < 2:
        return "Please enter your full name."
    if len(password) < 6:
        return "Password must be at least 6 characters."
    if password != confirm_password:
        return "Passwords do not match."
    return None
