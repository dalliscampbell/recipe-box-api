"""Seed the configured database with sample users and recipes.

Usage:  python init_db.py [development|testing|production]

The tables themselves are created by app.db.init_db (called from create_app),
so the schema lives in one place. This script only adds sample data, and only
when the tables are empty.
"""

import sqlite3
import sys

from app import create_app
from app.security import hash_password

USERS_SEED = [
    ("login_tester", "SuperSecret123!", "user"),   # id 1
    ("other_user", "OtherPass456!", "user"),       # id 2
    ("admin_user", "AdminPass789!", "admin"),      # id 3
]

SEED = [
    (
        "Shakshuka",
        "eggs, tomatoes, peppers, onion, cumin, paprika",
        "Simmer the sauce, crack in the eggs, cover until just set.",
        1,
        1,
    ),
    (
        "Overnight oats",
        "rolled oats, milk, yogurt, chia seeds, honey",
        "Stir everything together and refrigerate overnight.",
        1,
        1,
    ),
    (
        "Secret family hot sauce",
        "habaneros, garlic, vinegar, a secret ingredient",
        "If we wrote it down here, it wouldn't be a secret.",
        0,
        1,
    ),
]


def main(config_name="development"):
    app = create_app(config_name)  # also creates the tables
    path = app.config["DATABASE"]
    connection = sqlite3.connect(path)

    if connection.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        connection.executemany(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            [(u, hash_password(p), r) for u, p, r in USERS_SEED],
        )
        print(f"Seeded {len(USERS_SEED)} users into {path}.")

    existing = connection.execute("SELECT COUNT(*) FROM recipes").fetchone()[0]
    if existing == 0:
        connection.executemany(
            "INSERT INTO recipes (title, ingredients, instructions, is_public, owner_id)"
            " VALUES (?, ?, ?, ?, ?)",
            SEED,
        )
        print(f"Seeded {len(SEED)} recipes into {path}.")
    else:
        print(f"{path} already has {existing} recipes - nothing to do.")

    connection.commit()
    connection.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "development")