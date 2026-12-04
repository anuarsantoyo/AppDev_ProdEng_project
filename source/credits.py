"""
Stellt Funktionen zur Verwaltung des Credit-Guthabens von Benutzern bereit.

Das Modul ermöglicht das Abrufen, Aufladen und Abbuchen von Credits
sowie die Überprüfung, ob ein Benutzer über ausreichend Credits verfügt.

Die Datenbankoperationen werden über die zentrale
Datenbankverbindung aus source.utils.database_utils ausgeführt.
"""

from source.utils.database_utils import get_connection


def get_user_credits(user_id: str):
    """
    Ruft das aktuelle Credit-Guthaben eines Benutzers ab.

    Die Funktion sucht anhand der Benutzer-ID nach dem gespeicherten
    Credit-Guthaben in der Datenbank.

    Args:
        user_id (str): Eindeutige Kennung des Benutzers.

    Returns:
        int | None: Das aktuelle Credit-Guthaben oder None,
            wenn kein entsprechender Benutzer gefunden wurde.
    """
    # Stellt eine Verbindung zur Datenbank her.
    with get_connection() as connection:
        # Ruft das Credit-Guthaben des angegebenen Benutzers ab.
        result = connection.execute(
            """
            SELECT credits
            FROM users
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

        # Gibt das Guthaben zurück, sofern ein Benutzer gefunden wurde.
        return result["credits"] if result else None


def add_credits(user_id: str, amount: int):
    """
    Erhöht das Credit-Guthaben eines Benutzers.

    Die angegebene Anzahl an Credits wird zum bestehenden Guthaben
    des Benutzers addiert.

    Args:
        user_id (str): Eindeutige Kennung des Benutzers.
        amount (int): Anzahl der gutzuschreibenden Credits.

    Returns:
        CursorResult: Das Ergebnis der ausgeführten UPDATE-Anweisung.
            Bei einem nicht gefundenen Benutzer werden keine Datensätze
            verändert.
    """
    # Stellt eine Verbindung zur Datenbank her.
    with get_connection() as connection:
        # Addiert die angegebenen Credits zum bestehenden Guthaben.
        result = connection.execute(
            """
            UPDATE users
            SET credits = credits + ?
            WHERE user_id = ?
            """,
            (amount, user_id),
        )

        # Gibt das Ergebnis der Datenbankoperation zurück.
        return result


def deduct_credits(user_id: str, amount: int):
    """
    Verringert das Credit-Guthaben eines Benutzers.

    Die angegebene Anzahl an Credits wird vom bestehenden Guthaben
    des Benutzers abgezogen.

    Args:
        user_id (str): Eindeutige Kennung des Benutzers.
        amount (int): Anzahl der abzuziehenden Credits.

    Returns:
        CursorResult: Das Ergebnis der ausgeführten UPDATE-Anweisung.
            Bei einem nicht gefundenen Benutzer werden keine Datensätze
            verändert.
    """
    # Stellt eine Verbindung zur Datenbank her.
    with get_connection() as connection:
        # Zieht die angegebenen Credits vom bestehenden Guthaben ab.
        result = connection.execute(
            """
            UPDATE users
            SET credits = credits - ?
            WHERE user_id = ?
            """,
            (amount, user_id),
        )

        # Gibt das Ergebnis der Datenbankoperation zurück.
        return result


def has_enough_credits(user_id: str, amount: int):
    """
    Überprüft, ob ein Benutzer über ausreichend Credits verfügt.

    Dazu wird zunächst das aktuelle Credit-Guthaben des Benutzers
    abgerufen und anschließend mit der benötigten Anzahl verglichen.

    Args:
        user_id (str): Eindeutige Kennung des Benutzers.
        amount (int): Benötigte Anzahl an Credits.

    Returns:
        bool: True, wenn der Benutzer existiert und ausreichend Credits
            besitzt. Andernfalls wird False zurückgegeben.
    """
    # Ruft das aktuelle Credit-Guthaben des Benutzers ab.
    user_credits = get_user_credits(user_id)

    # Prüft, ob der Benutzer existiert und sein Guthaben ausreicht.
    return user_credits is not None and user_credits >= amount
