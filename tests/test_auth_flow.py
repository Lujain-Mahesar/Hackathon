"""Tests for register, login and protected access."""

import pytest

from services.auth_service import get_current_user, login, register


def test_register_login_and_access_protected_function():
    user_id = register("aisha_khan", "strongpass123")
    assert user_id > 0

    token = login("aisha_khan", "strongpass123")
    user = get_current_user(token)

    assert user["id"] == user_id
    assert user["username"] == "aisha_khan"


def test_duplicate_username_is_rejected():
    register("bilal_ahmed", "password123")
    with pytest.raises(ValueError):
        register("bilal_ahmed", "anotherpass456")


def test_short_password_is_rejected():
    with pytest.raises(ValueError):
        register("sana_malik", "short")


def test_short_username_is_rejected():
    with pytest.raises(ValueError):
        register("ab", "password123")


def test_wrong_password_is_rejected():
    register("omar_farooq", "password123")
    with pytest.raises(ValueError):
        login("omar_farooq", "wrongpassword")


def test_bad_token_is_rejected():
    with pytest.raises(Exception):
        get_current_user("not-a-real-token")
