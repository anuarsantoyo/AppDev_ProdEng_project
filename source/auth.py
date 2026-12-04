import hashlib
import hmac
import os
from dbm import sqlite3

from config import PBKDF2_ITERATIONS
from source.utils.database_utils import get_connection
from source.utils.email_utils import is_valid_email, normalize_email
from source.utils.password_utils import get_password_validation_errors


def hash_password(password: str, salt: bytes) -> bytes:
    """Erstellt einen Passwort-Hash mit PBKDF2-HMAC-SHA256.

    Args:
        password (str): Das zu hashende Passwort.
        salt (bytes): Der zufällig generierte Salt-Wert.

    Returns:
        bytes: Der berechnete Passwort-Hash.
    """
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )


def register_user(user_id: str, password: str) -> tuple[bool, str]:
    """Registriert einen neuen Benutzer in der bestehenden Datenbank.

    Die E-Mail-Adresse wird normalisiert und validiert. Anschließend
    wird das Passwort auf seine Gültigkeit überprüft, gehasht und
    gemeinsam mit dem Salt in der Datenbank gespeichert.

    Args:
        user_id (str): Die E-Mail-Adresse des Benutzers.
        password (str): Das Passwort des Benutzers.

    Returns:
        tuple[bool, str]: Ein Tupel aus einem Erfolgsstatus und
        einer entsprechenden Rückmeldung.
    """
    user_id = normalize_email(user_id)

    # E-Mail-Adresse validieren.
    if not is_valid_email(user_id):
        return False, "Bitte gib eine gültige E-Mail-Adresse ein."

    # Passwort auf gültige Kriterien überprüfen.
    password_errors = get_password_validation_errors(password)

    if password_errors:
        return False, " ".join(password_errors)

    # Passwort mit einem zufällig generierten Salt hashen.
    salt = os.urandom(16)
    password_hash = hash_password(password, salt)

    # Salt und Passwort-Hash kombinieren.
    # Das bestehende Datenbankschema stellt nur key_hash bereit.
    key_hash = salt + password_hash

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO users (user_id, key_hash)
                VALUES (?, ?)
                """,
                (user_id, key_hash),
            )

        return True, "Konto erfolgreich erstellt."

    except sqlite3.IntegrityError:
        return False, "Diese E-Mail-Adresse ist bereits registriert."


def verify_user(user_id: str, password: str) -> bool:
    """Authentifiziert einen Benutzer anhand seiner E-Mail-Adresse.

    Die gespeicherten Passwortdaten werden aus der Datenbank geladen.
    Anschließend wird der Passwort-Hash mit dem gespeicherten Salt
    erneut berechnet und sicher mit dem gespeicherten Hash verglichen.

    Args:
        user_id (str): Die E-Mail-Adresse des Benutzers.
        password (str): Das eingegebene Passwort.

    Returns:
        bool: True, wenn die Zugangsdaten korrekt sind,
        andernfalls False.
    """
    user_id = normalize_email(user_id)

    # E-Mail-Adresse validieren.
    if not is_valid_email(user_id):
        return False

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT key_hash
            FROM users
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

    if row is None:
        return False

    # Gespeicherten Salt und Passwort-Hash auslesen.
    stored_key_hash = row["key_hash"]

    if stored_key_hash is None:
        return False

    stored_key_hash = bytes(stored_key_hash)

    # Länge des kombinierten Salt- und Hash-Wertes überprüfen.
    if len(stored_key_hash) != 48:
        return False

    salt = stored_key_hash[:16]
    stored_hash = stored_key_hash[16:]

    # Eingegebenes Passwort mit dem gespeicherten Salt hashen.
    candidate_hash = hash_password(password, salt)

    # Passwort-Hashes mit einem zeitkonstanten Vergleich überprüfen.
    return hmac.compare_digest(
        stored_hash,
        candidate_hash,
    )
