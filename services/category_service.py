"""Category rules: create, rename, delete and list."""

from core.config import get_db_path
from repositories import category_repo, transaction_repo
from repositories.database import get_connection
from services.errors import NotFoundError
from services.identity import current_user_id

DEFAULT_CATEGORIES = [
    ("Salary", "income"),
    ("Freelance", "income"),
    ("Food", "expense"),
    ("Transport", "expense"),
    ("Rent", "expense"),
    ("Utilities", "expense"),
    ("Education", "expense"),
    ("Shopping", "expense"),
    ("Health", "expense"),
]

VALID_KINDS = ("income", "expense")


def _user_id(token):
    """Return the user id from a valid token for an existing account."""
    return current_user_id(token)


def _clean_name(name):
    """Return a trimmed category name or raise a friendly error."""
    name = (name or "").strip()
    if not name:
        raise ValueError("Category name cannot be empty.")
    return name


def _check_kind(kind):
    """Raise an error when the kind is not income or expense."""
    if kind not in VALID_KINDS:
        raise ValueError("Category type must be income or expense.")


def create_default_categories(connection, user_id):
    """Insert the starter categories for a brand new user."""
    for name, kind in DEFAULT_CATEGORIES:
        category_repo.create_category(connection, user_id, name, kind)


def list_categories(token, kind=None):
    """Return the signed-in user's categories."""
    user_id = _user_id(token)
    if kind is not None:
        _check_kind(kind)
    connection = get_connection(get_db_path())
    try:
        return category_repo.list_categories(connection, user_id, kind)
    finally:
        connection.close()


def get_category(token, category_id):
    """Return one category or raise NotFoundError."""
    user_id = _user_id(token)
    connection = get_connection(get_db_path())
    try:
        category = category_repo.get_category(connection, user_id, category_id)
    finally:
        connection.close()
    if not category:
        raise NotFoundError("Category not found.")
    return category


def create_category(token, name, kind):
    """Create a category for the signed-in user and return its id."""
    user_id = _user_id(token)
    name = _clean_name(name)
    _check_kind(kind)
    connection = get_connection(get_db_path())
    try:
        if category_repo.get_category_by_name(connection, user_id, name):
            raise ValueError("A category with this name already exists.")
        category_id = category_repo.create_category(connection, user_id, name, kind)
        connection.commit()
        return category_id
    finally:
        connection.close()


def rename_category(token, category_id, new_name):
    """Rename a category that belongs to the signed-in user."""
    user_id = _user_id(token)
    new_name = _clean_name(new_name)
    connection = get_connection(get_db_path())
    try:
        category = category_repo.get_category(connection, user_id, category_id)
        if not category:
            raise NotFoundError("Category not found.")
        duplicate = category_repo.get_category_by_name(connection, user_id, new_name)
        if duplicate and duplicate["id"] != category_id:
            raise ValueError("A category with this name already exists.")
        category_repo.update_category(connection, user_id, category_id, new_name)
        connection.commit()
    finally:
        connection.close()


def delete_category(token, category_id):
    """Delete an unused category that belongs to the signed-in user."""
    user_id = _user_id(token)
    connection = get_connection(get_db_path())
    try:
        category = category_repo.get_category(connection, user_id, category_id)
        if not category:
            raise NotFoundError("Category not found.")
        used = transaction_repo.count_for_category(connection, user_id, category_id)
        if used:
            raise ValueError(
                "This category has transactions. Move or delete them first."
            )
        category_repo.delete_category(connection, user_id, category_id)
        connection.commit()
    finally:
        connection.close()
