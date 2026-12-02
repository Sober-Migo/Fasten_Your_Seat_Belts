"""Database helpers: connection for the FastAPI service."""

from .executor import get_connection as open_database


def get_connection(db_path=None):
    """Open a connection to the Kaggle Online Retail database."""
    return open_database(db_path)
