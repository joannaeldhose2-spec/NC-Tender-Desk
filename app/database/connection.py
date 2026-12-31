import sqlite3
import os

# Get the project root directory
BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

# SQLite database location
DB_PATH = os.path.join(BASE_DIR, "data", "college.db")


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return connection