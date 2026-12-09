"""Create repeatable demo data for Hisaab."""

import calendar
import datetime
import random

from core.config import get_db_path
from core.security import hash_password
from repositories import budget_repo, category_repo, transaction_repo, user_repo
from repositories.database import get_connection, init_db
from services import category_service

DEMO_PASSWORD = "Demo@2026"
RANDOM_SEED = 2026
FOOD_DESCRIPTIONS = [
    "Groceries at Imtiaz",
    "Lunch at Do Darya",
    "Karachi Biryani House",
    "Foodpanda dinner",
    "Chai and samosa",
]
TRANSPORT_DESCRIPTIONS = [
    "Careem ride",
    "Fuel at Shell",
    "Rickshaw fare",
    "Bus card top-up",
]
EDUCATION_DESCRIPTIONS = [
    "Course fee",
    "Textbooks",
    "Online workshop",
]
SHOPPING_DESCRIPTIONS = [
    "Winter jacket",
    "Household items",
    "Gift for family",
    "Shoes from Bata",
    "Kitchenware",
]
HEALTH_DESCRIPTIONS = [
    "Pharmacy",
    "Doctor visit",
    "Lab test",
]


def _date_in_month(today, months_ago, day):
    """Return a date in a recent month, never after today."""
    year = today.year
    month = today.month - months_ago
    while month < 1:
        month += 12
        year -= 1
    last_day = calendar.monthrange(year, month)[1]
    day = min(day, last_day)
    if months_ago == 0:
        day = min(day, today.day)
    return datetime.date(year, month, day)


def _month_key(today, months_ago):
    """Return the YYYY-MM key for a recent month."""
    return _date_in_month(today, months_ago, 1).strftime("%Y-%m")


def _random_date(today, months_ago, rng):
    """Return a random date in a recent month, not after today."""
    return _date_in_month(today, months_ago, rng.randint(1, 28))


def _adjust_amounts(amounts, target, low, high):
    """Adjust rupee amounts so their total equals the target."""
    difference = target - sum(amounts)
    index = 0
    attempts = 0
    while difference != 0 and attempts < len(amounts) * 20:
        position = index % len(amounts)
        amount = amounts[position]
        if difference > 0:
            step = min(difference, high - amount)
            amounts[position] += step
            difference -= step
        else:
            step = min(-difference, amount - low)
            amounts[position] -= step
            difference += step
        index += 1
        attempts += 1
    if difference != 0:
        raise ValueError("The target amount cannot fit the allowed range.")
    return amounts


def _amounts(rng, count, low, high, target):
    """Return random rupee amounts that add up to the target."""
    amounts = [rng.randint(low, high) for _ in range(count)]
    return _adjust_amounts(amounts, target, low, high)


def _add(connection, user_id, category, rupees, description, tx_date, created):
    """Insert one demo transaction with an amount in paisa."""
    transaction_repo.create_transaction(
        connection,
        user_id,
        category["id"],
        rupees * 100,
        category["kind"],
        description,
        tx_date.isoformat(),
    )
    created.append(rupees * 100)


def _add_many(
    connection, user_id, category, amounts, descriptions, today, months_ago, rng, created
):
    """Insert one month of random expense transactions."""
    for rupees in amounts:
        _add(
            connection,
            user_id,
            category,
            rupees,
            rng.choice(descriptions),
            _random_date(today, months_ago, rng),
            created,
        )


def _prepare_user(connection, username):
    """Clear one demo user's data and rebuild the default categories."""
    user = user_repo.get_user_by_username(connection, username)
    if user:
        user_id = user["id"]
        transaction_repo.delete_for_user(connection, user_id)
        budget_repo.delete_for_user(connection, user_id)
        category_repo.delete_for_user(connection, user_id)
        user_repo.update_password_hash(
            connection, user_id, hash_password(DEMO_PASSWORD)
        )
    else:
        user_id = user_repo.create_user(
            connection, username, hash_password(DEMO_PASSWORD)
        )
    category_service.create_default_categories(connection, user_id)
    return user_id


def _category_map(connection, user_id):
    """Return one user's categories keyed by name."""
    rows = category_repo.list_categories(connection, user_id)
    return {row["name"]: row for row in rows}


def _add_budgets(connection, user_id, categories, today, count, limits):
    """Create the same budgets for several recent months."""
    for months_ago in range(count):
        month = _month_key(today, months_ago)
        for name, limit_rupees in limits.items():
            budget_repo.create_budget(
                connection,
                user_id,
                categories[name]["id"],
                month,
                limit_rupees * 100,
            )


def _seed_ayesha(connection, user_id, today, rng):
    """Create six months of Ayesha's transactions and budgets."""
    categories = _category_map(connection, user_id)
    created = []
    factors = {0: 1.0, 1: 1.12, 2: 0.9, 3: 1.18, 4: 0.95, 5: 1.05}
    freelance_months = {0, 2, 4}

    for months_ago in range(5, -1, -1):
        factor = factors[months_ago]
        _add(
            connection,
            user_id,
            categories["Salary"],
            85000,
            "Monthly salary",
            _date_in_month(today, months_ago, 1),
            created,
        )
        if months_ago in freelance_months:
            _add(
                connection,
                user_id,
                categories["Freelance"],
                rng.randint(8000, 25000),
                "Freelance project",
                _date_in_month(today, months_ago, 15),
                created,
            )
        _add(
            connection,
            user_id,
            categories["Rent"],
            25000,
            "House rent",
            _date_in_month(today, months_ago, 2),
            created,
        )

        utilities = 6500 if months_ago == 0 else rng.randint(5000, 9000)
        _add(
            connection,
            user_id,
            categories["Utilities"],
            utilities,
            "Electricity and internet",
            _date_in_month(today, months_ago, 10),
            created,
        )

        food_count = rng.randint(15, 25)
        if months_ago == 0:
            food_target = 27600
        else:
            food_target = int(rng.randint(16000, 19500) * factor)
        food_amounts = _amounts(rng, food_count, 300, 2500, food_target)
        _add_many(
            connection,
            user_id,
            categories["Food"],
            food_amounts,
            FOOD_DESCRIPTIONS,
            today,
            months_ago,
            rng,
            created,
        )

        transport_count = rng.randint(8, 14)
        if months_ago == 0:
            transport_target = 5500
        else:
            transport_target = int(rng.randint(3000, 7000) * factor)
        transport_target = max(transport_target, transport_count * 200)
        transport_target = min(transport_target, transport_count * 1500)
        transport_amounts = _amounts(
            rng, transport_count, 200, 1500, transport_target
        )
        _add_many(
            connection,
            user_id,
            categories["Transport"],
            transport_amounts,
            TRANSPORT_DESCRIPTIONS,
            today,
            months_ago,
            rng,
            created,
        )

        education_count = rng.randint(1, 3)
        education_amounts = [
            rng.randint(1500, 6000) for _ in range(education_count)
        ]
        _add_many(
            connection,
            user_id,
            categories["Education"],
            education_amounts,
            EDUCATION_DESCRIPTIONS,
            today,
            months_ago,
            rng,
            created,
        )

        shopping_count = rng.randint(3, 5)
        if months_ago == 0:
            shopping_target = 11500
        else:
            shopping_target = int(rng.randint(2500, 7000) * factor)
        shopping_target = max(shopping_target, shopping_count * 800)
        shopping_target = min(shopping_target, shopping_count * 5000)
        shopping_amounts = _amounts(
            rng, shopping_count, 800, 5000, shopping_target
        )
        _add_many(
            connection,
            user_id,
            categories["Shopping"],
            shopping_amounts,
            SHOPPING_DESCRIPTIONS,
            today,
            months_ago,
            rng,
            created,
        )

        health_count = rng.randint(1, 3)
        health_amounts = [rng.randint(500, 4000) for _ in range(health_count)]
        _add_many(
            connection,
            user_id,
            categories["Health"],
            health_amounts,
            HEALTH_DESCRIPTIONS,
            today,
            months_ago,
            rng,
            created,
        )

    _add_budgets(
        connection,
        user_id,
        categories,
        today,
        6,
        {
            "Food": 30000,
            "Transport": 8000,
            "Shopping": 10000,
            "Utilities": 9000,
        },
    )
    return len(created)


def _seed_bilal(connection, user_id, today, rng):
    """Create three months of Bilal's smaller transactions and budgets."""
    categories = _category_map(connection, user_id)
    created = []

    for months_ago in range(2, -1, -1):
        _add(
            connection,
            user_id,
            categories["Salary"],
            55000,
            "Monthly salary",
            _date_in_month(today, months_ago, 1),
            created,
        )
        _add(
            connection,
            user_id,
            categories["Rent"],
            15000,
            "Shared apartment rent",
            _date_in_month(today, months_ago, 2),
            created,
        )
        _add(
            connection,
            user_id,
            categories["Utilities"],
            rng.randint(2500, 4500),
            "Utility bills",
            _date_in_month(today, months_ago, 10),
            created,
        )

        food_count = rng.randint(8, 12)
        food_target = rng.randint(5000, 8000)
        food_amounts = _amounts(rng, food_count, 300, 1200, food_target)
        _add_many(
            connection,
            user_id,
            categories["Food"],
            food_amounts,
            FOOD_DESCRIPTIONS,
            today,
            months_ago,
            rng,
            created,
        )

        transport_count = rng.randint(4, 6)
        transport_target = rng.randint(1200, 2500)
        transport_amounts = _amounts(
            rng, transport_count, 200, 800, transport_target
        )
        _add_many(
            connection,
            user_id,
            categories["Transport"],
            transport_amounts,
            TRANSPORT_DESCRIPTIONS,
            today,
            months_ago,
            rng,
            created,
        )

        shopping_count = rng.randint(1, 2)
        shopping_amounts = [
            rng.randint(800, 2500) for _ in range(shopping_count)
        ]
        _add_many(
            connection,
            user_id,
            categories["Shopping"],
            shopping_amounts,
            SHOPPING_DESCRIPTIONS,
            today,
            months_ago,
            rng,
            created,
        )

    _add_budgets(
        connection,
        user_id,
        categories,
        today,
        3,
        {"Food": 12000, "Transport": 4000},
    )
    return len(created)


def seed():
    """Rebuild the demo users and return their transaction counts."""
    db_path = get_db_path()
    init_db(db_path)
    today = datetime.date.today()
    rng = random.Random(RANDOM_SEED)
    connection = get_connection(db_path)
    try:
        ayesha_id = _prepare_user(connection, "ayesha")
        bilal_id = _prepare_user(connection, "bilal")
        counts = {
            "ayesha": _seed_ayesha(connection, ayesha_id, today, rng),
            "bilal": _seed_bilal(connection, bilal_id, today, rng),
        }
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    return counts


def seed_if_empty():
    """Seed demo data only when the users table is empty."""
    db_path = get_db_path()
    connection = get_connection(db_path)
    try:
        has_users = user_repo.count_users(connection) > 0
    finally:
        connection.close()
    if has_users:
        return None
    return seed()


def main():
    """Print the demo credentials and transaction counts."""
    counts = seed()
    for username in ("ayesha", "bilal"):
        print(
            f"Username: {username} | Password: {DEMO_PASSWORD} | "
            f"Transactions: {counts[username]}"
        )


if __name__ == "__main__":
    main()
