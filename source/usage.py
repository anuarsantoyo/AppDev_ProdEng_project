"""
Stellt Funktionen zur Protokollierung und Abfrage der API-Nutzung bereit.

Das Modul ermöglicht das Speichern einzelner Nutzungsvorgänge
sowie die Auswertung der verbrauchten Credits eines Benutzers.

Die Datenbankoperationen werden über die zentrale
Datenbankverbindung aus source.utils.database_utils ausgeführt.
"""

from source.utils.database_utils import get_connection


def log_usage(user_id: str, action: str, credits: int) -> None:
    """
    Protokolliert einen Nutzungsvorgang in der Datenbank.

    Jeder Vorgang wird mit der Benutzer-ID, der ausgeführten Aktion
    und der Anzahl der verwendeten Credits gespeichert.
    Der Zeitstempel wird automatisch durch die Datenbank erzeugt.

    Args:
        user_id (str): Eindeutige Kennung des Benutzers.
        action (str): Beschreibung der ausgeführten Aktion.
        credits (int): Anzahl der verbrauchten oder gutgeschriebenen Credits.
    """
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO usage (user_id, action, credits)
            VALUES (?, ?, ?)
            """,
            (user_id, action, credits),
        )


def get_user_usage(user_id: str) -> list:
    """
    Ruft sämtliche protokollierten Nutzungsvorgänge eines Benutzers ab.

    Die Einträge werden chronologisch absteigend nach ihrem Zeitstempel
    sortiert, sodass der aktuellste Vorgang zuerst angezeigt wird.

    Args:
        user_id (str): Eindeutige Kennung des Benutzers.

    Returns:
        list: Liste aller Nutzungsvorgänge des Benutzers.
    """
    with get_connection() as connection:
        result = connection.execute(
            """
            SELECT action, credits, ts
            FROM usage
            WHERE user_id = ?
            ORDER BY ts DESC
            """,
            (user_id,),
        ).fetchall()

        return [dict(row) for row in result]


def get_total_usage(user_id: str) -> int:
    """
    Berechnet die insgesamt verbuchten Credits eines Benutzers.

    Die Credit-Werte aller protokollierten Nutzungsvorgänge werden
    addiert. Das Ergebnis wird auf null gesetzt, wenn keine Einträge
    vorhanden sind.

    Args:
        user_id (str): Eindeutige Kennung des Benutzers.

    Returns:
        int: Summe der verbuchten Credits.
    """
    with get_connection() as connection:
        result = connection.execute(
            """
            SELECT COALESCE(SUM(credits), 0) AS total
            FROM usage
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

        return result["total"]
