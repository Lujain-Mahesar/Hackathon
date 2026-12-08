# Hisaab

Hisaab is a Smart Personal Finance and Expense Management System. This version
contains the project skeleton and the authentication system only.

## Run the app

```bash
pip install -r requirements.txt
streamlit run app.py
```

The database is created automatically at the path in `DATABASE_PATH`
(`hisaab.db` by default).

## Configuration

Copy `.env.example` to `.env` and set the values:

- `DATABASE_PATH` - where the SQLite database is stored.
- `JWT_SECRET` - the secret used to sign tokens.

If `JWT_SECRET` is missing, Hisaab creates a random one in `.local_secret`
(git-ignored) and reuses it on later runs.

## Run the tests

```bash
pytest
```

Tests use a separate temporary SQLite database and a test-only JWT secret, so
the demo database is never touched.

## Project structure

- `app.py` - Streamlit entry point and navigation.
- `pages/` - Streamlit UI only (no SQL, no business rules).
- `services/` - business rules, validation and ownership checks.
- `repositories/` - all SQL statements.
- `core/` - configuration, password hashing and JWT helpers.
- `tests/` - pytest suite with a temporary database.
- `.github/workflows/ci.yml` - CI that runs the tests on push and pull request.

## Requirements to code and tests

| Requirement | Code | Tests |
| --- | --- | --- |
| Passwords hashed with bcrypt | `core/security.py` (`hash_password`, `verify_password`) | `tests/test_security.py::test_hash_and_verify_password` |
| JWT signed with HS256, claims `sub`, `iat`, `exp` | `core/security.py` (`create_token`) | `tests/test_security.py::test_token_has_expected_claims` |
| Token expiry | `core/security.py` (`decode_token`) | `tests/test_security.py::test_expired_token_raises_clear_error` |
| Invalid signature detected | `core/security.py` | `tests/test_security.py::test_invalid_signature_raises_clear_error` |
| Malformed token detected | `core/security.py` | `tests/test_security.py::test_malformed_token_raises_clear_error` |
| Missing token detected | `core/security.py` | `tests/test_security.py::test_missing_token_raises_clear_error` |
| Secret from environment or local file | `core/config.py` (`get_jwt_secret`) | `tests/conftest.py` (test-only secret) |
| Register, login and protected access | `services/auth_service.py` | `tests/test_auth_flow.py::test_register_login_and_access_protected_function` |
| Duplicate username rejected | `services/auth_service.py` (`register`) | `tests/test_auth_flow.py::test_duplicate_username_is_rejected` |
| Short password rejected | `services/auth_service.py` (`register`) | `tests/test_auth_flow.py::test_short_password_is_rejected` |
| All SQL in repositories | `repositories/database.py`, `repositories/user_repo.py` | `tests/test_auth_flow.py` |
| Separate temporary test database | `tests/conftest.py` (`temp_database`) | All tests |
