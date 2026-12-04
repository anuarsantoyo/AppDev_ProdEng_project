import sqlite3

from source.utils.paths import DATABASE_PATH


def get_connection():
    """Stellt eine Verbindung zur bestehenden SQLite-Datenbank her.

    Die Zeilen der Datenbankabfragen werden als sqlite3.Row-Objekte
    zurückgegeben, sodass ein Zugriff über Spaltennamen möglich ist.

    Returns:
        sqlite3.Connection: Verbindung zur SQLite-Datenbank.
    """
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    return connection
