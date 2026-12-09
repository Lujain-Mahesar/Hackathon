# Hisaab

[![CI](https://github.com/OWNER/REPOSITORY/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/REPOSITORY/actions/workflows/ci.yml)

Hisaab is a Smart Personal Finance and Expense Management System. It helps a
person track income and expenses, organise spending by category, set monthly
budgets, see overspending warnings, review a dashboard and export transactions
as CSV.

## Features

- Register and sign in with bcrypt-hashed passwords and signed JWT sessions.
- Create, rename and delete personal income and expense categories.
- Add, edit, filter and delete income and expense transactions.
- Set monthly budgets per expense category with warning and over-budget states.
- View monthly summaries, category spending, a six-month trend and recent
  transactions on the dashboard.
- Export the signed-in user's transactions for a date range as CSV.
- Load repeatable demo accounts and six months of realistic demo data.

## Architecture

```text
pages/ (Streamlit UI only)
    |
    v
services/ (business rules, validation, ownership checks)
    |
    v
repositories/ (all SQL statements)
    |
    v
SQLite database (hisaab.db)

core/ provides configuration, bcrypt password hashing and JWT signing
and verification to the service layer.
```

- `pages/` contains Streamlit UI only, with no SQL and no business rules.
- `services/` contains validation, business rules and ownership checks.
- `repositories/` contains all SQL statements.
- `core/` contains configuration, password hashing and JWT helpers.
- `tests/` contains unit, isolation, security and integration tests.

## How to run

### Install

```bash
pip install -r requirements.txt
```

### Run the app

```bash
streamlit run app.py
```

The database is created automatically at the path in `DATABASE_PATH`
(`hisaab.db` by default).

### Run the tests

```bash
python -m pytest -q
```

Tests use a separate temporary SQLite database and a test-only JWT secret, so
the demo database is never touched.

### Load demo data

```bash
python -m scripts.seed_demo
```

### Demo accounts

| Username | Password |
| --- | --- |
| `ayesha` | `Demo@2026` |
| `bilal` | `Demo@2026` |

## Configuration

Copy `.env.example` to `.env` and set the values:

- `DATABASE_PATH` - where the SQLite database is stored.
- `JWT_SECRET` - the secret used to sign tokens.

If `JWT_SECRET` is missing, Hisaab creates a random one in `.local_secret`
(git-ignored) and reuses it on later runs.

## Security design

- Passwords are hashed with bcrypt and never stored in plain text. Stored
  hashes start with `$2b$`.
- JWTs are signed with HS256 and contain `sub`, `iat` and `exp` claims. Tokens
  expire after 60 minutes.
- The JWT secret comes from the environment or the git-ignored `.local_secret`
  file. It is never hard-coded.
- Every token is validated before use, and tokens for deleted accounts are
  rejected.
- Every user-owned SQL query filters by `user_id`. Ownership checks stop one
  user from reading, editing or deleting another user's records.
- All SQL uses parameter placeholders, so text such as SQL injection attempts
  is stored and searched as plain text.
- Tests run against temporary databases with a test-only JWT secret.

## Requirement to code and tests

| Requirement | Code | Test |
| --- | --- | --- |
| Authentication | `services/auth_service.py`, `core/security.py` | `tests/test_auth_flow.py`, `tests/test_integration.py` |
| JWT validation | `core/security.py`, `services/identity.py` | `tests/test_security.py`, `tests/test_security_rules.py` |
| Categories | `services/category_service.py`, `repositories/category_repo.py`, `pages/categories.py` | `tests/test_categories.py`, `tests/test_security_rules.py` |
| Transactions | `services/transaction_service.py`, `repositories/transaction_repo.py`, `pages/transactions.py` | `tests/test_transactions.py`, `tests/test_security_rules.py` |
| Budgets | `services/budget_service.py`, `repositories/budget_repo.py`, `pages/budgets.py` | `tests/test_budgets.py`, `tests/test_security_rules.py` |
| Analytics | `services/analytics_service.py`, `repositories/analytics_repo.py` | `tests/test_analytics.py`, `tests/test_integration.py` |
| CSV export | `services/analytics_service.py` (`export_csv`), `pages/dashboard.py` | `tests/test_analytics.py`, `tests/test_integration.py` |
| User isolation | `repositories/*_repo.py` (every user query filters `user_id`), `services/identity.py` | `tests/test_isolation.py`, `tests/test_security_rules.py` |
| CI | `.github/workflows/ci.yml` | All tests on every push and pull request |

## Screenshots

### Sign in
![Sign in](docs/screenshots/login.png)

### Dashboard
![Dashboard](docs/screenshots/dashboard.png)

### Transactions
![Transactions](docs/screenshots/transactions.png)

### Budgets
![Budgets](docs/screenshots/budgets.png)

### Categories
![Categories](docs/screenshots/categories.png)

## Team
Lujain Mahesar, Parwasha Fatah and Shifa Fatima.

## 🎥 Project Demo

Watch the Hisaab application demonstration:

[▶ Watch Hisaab Demo](demo/Hisaab_Demo.mp4)
