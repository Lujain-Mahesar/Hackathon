# Hisaab

Hisaab is a Smart Personal Finance and Expense Management System. It supports
sign-in, categories, transactions, monthly budgets, a dashboard, overspending
warnings and CSV export.

## Run the app

```bash
pip install -r requirements.txt
streamlit run app.py
```

The database is created automatically at the path in `DATABASE_PATH`
(`hisaab.db` by default).

## Demo accounts

Load repeatable demo data into the normal app database:

```bash
python -m scripts.seed_demo
```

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
| All SQL in repositories | `repositories/database.py`, `repositories/user_repo.py`, `repositories/category_repo.py`, `repositories/transaction_repo.py`, `repositories/budget_repo.py`, `repositories/analytics_repo.py` | `tests/test_categories.py`, `tests/test_transactions.py`, `tests/test_budgets.py`, `tests/test_analytics.py` |
| Separate temporary test database | `tests/conftest.py` (`temp_database`) | All tests |
| Default categories on registration | `services/auth_service.py` (`register`), `services/category_service.py` | `tests/test_categories.py::test_default_categories_are_created_on_registration` |
| Duplicate or empty category rejected | `services/category_service.py` | `tests/test_categories.py::test_duplicate_category_name_is_rejected`, `test_empty_category_name_is_rejected` |
| Cannot delete a category in use | `services/category_service.py` (`delete_category`) | `tests/test_categories.py::test_deleting_category_in_use_is_blocked` |
| Amount must be positive integer paisa | `services/transaction_service.py` (`_valid_amount`) | `tests/test_transactions.py::test_zero_amount_is_rejected`, `test_negative_amount_is_rejected` |
| Date valid and not in the future | `services/transaction_service.py` (`_valid_date`) | `tests/test_transactions.py::test_future_date_is_rejected`, `test_invalid_date_is_rejected` |
| Category must belong to user and match kind | `services/transaction_service.py` (`_owned_category`) | `tests/test_transactions.py::test_wrong_category_kind_is_rejected` |
| Transaction filters and newest-first order | `services/transaction_service.py`, `repositories/transaction_repo.py` | `tests/test_transactions.py::test_filters_by_kind_category_text_and_date` |
| Monthly budget per expense category | `services/budget_service.py` (`set_budget`), `repositories/budget_repo.py` | `tests/test_budgets.py::test_set_budget_creates_then_updates` |
| Budget spending uses only the selected month | `services/budget_service.py` (`get_budget_status`), `repositories/budget_repo.py` (`spent_by_category`) | `tests/test_budgets.py::test_budget_uses_only_selected_month_expenses` |
| Status thresholds at 79%, 80%, 100% and 101% | `services/budget_service.py` (`calculate_status`) | `tests/test_budgets.py::test_calculate_status_boundaries` |
| Overspending warnings on the Budgets page | `pages/budgets.py`, `assets/style.css` | Manual check with `streamlit run app.py` |
| Dashboard monthly summary and changes | `services/analytics_service.py` (`get_summary`), `repositories/analytics_repo.py` | `tests/test_analytics.py::test_summary_monthly_totals` |
| Savings rate and percent change helpers | `services/analytics_service.py` (`savings_rate`, `percent_change`) | `tests/test_analytics.py::test_savings_rate_zero_income_normal_and_negative`, `test_percent_change_previous_zero_increase_and_decrease` |
| Spending by category and six-month trend | `services/analytics_service.py`, `repositories/analytics_repo.py` | `tests/test_analytics.py::test_category_breakdown_and_monthly_totals` |
| CSV export with the expected header | `services/analytics_service.py` (`export_csv`), `pages/dashboard.py` | `tests/test_analytics.py::test_csv_export_has_expected_header_and_only_this_users_rows` |
| Users cannot see other users' analytics | `repositories/analytics_repo.py` (every query filters `user_id`) | `tests/test_analytics.py::test_other_user_never_sees_analytics` |
| Users cannot touch other users' data | `repositories/category_repo.py`, `repositories/transaction_repo.py`, `repositories/budget_repo.py`, `repositories/analytics_repo.py` (every query filters `user_id`) | `tests/test_isolation.py` |
