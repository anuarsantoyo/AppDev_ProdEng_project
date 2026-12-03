"""
Streamlit-Frontend für den Immobilien-Agenten.

Die Anwendung stellt eine webbasierte Benutzeroberfläche für einen
Immobilien-Agenten bereit. Benutzer können sich registrieren, anmelden
und anschließend über eine Chat-Oberfläche mit dem Agenten kommunizieren.

Start:
    pip install streamlit requests
    streamlit run streamlit_app.py

Konfiguration (optional, empfohlen über Umgebungsvariablen oder Streamlit Secrets):
    AGENT_API_URL=http://127.0.0.1:8000/v1/chat/
    STREAMLIT_USERS_DB=users.sqlite3

Hinweis:
    - Registrierung und Login werden lokal in SQLite verwaltet.
    - Passwörter werden mit PBKDF2-HMAC-SHA256 gehasht und niemals
      im Klartext gespeichert.
    - Für den produktiven Betrieb sollten HTTPS, eine dauerhafte und
      geschützte Datenbank sowie ein serverseitiges Benutzer- und
      Session-Management eingesetzt werden.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

import requests
import streamlit as st

APP_TITLE = "Immo-Agent"
API_URL = os.getenv("AGENT_API_URL", "http://127.0.0.1:8000/v1/chat/")
DB_PATH = Path(os.getenv("STREAMLIT_USERS_DB", "users.sqlite3"))
PBKDF2_ITERATIONS = 310_000


# ---------------------------------------------------------------------------
# Datenbank und Authentifizierung
# ---------------------------------------------------------------------------


def get_connection() -> sqlite3.Connection:
    """
    Stelle eine Verbindung zur SQLite-Datenbank her.

    Erstelle die Benutzertabelle, falls diese noch nicht existiert,
    und bestätige die Datenbanktransaktion.

    Returns:
        sqlite3.Connection: Geöffnete Verbindung zur SQLite-Datenbank.
    """
    connection = sqlite3.connect(DB_PATH)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY COLLATE NOCASE,
            password_hash BLOB NOT NULL,
            salt BLOB NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    connection.commit()
    return connection


def hash_password(password: str, salt: bytes) -> bytes:
    """
    Erzeuge einen kryptografischen Passwort-Hash mit PBKDF2-HMAC-SHA256.

    Args:
        password: Das zu hashende Passwort.
        salt: Ein zufällig erzeugter Salt-Wert.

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
    """
    Registriere einen neuen Benutzer in der SQLite-Datenbank.

    Überprüfe die Eingaben, erzeuge einen zufälligen Salt-Wert und
    speichere den daraus berechneten Passwort-Hash.

    Args:
        user_id: Der gewünschte Benutzername.
        password: Das Passwort des neuen Benutzers.

    Returns:
        tuple[bool, str]: Ein Tupel aus Erfolgsstatus und Statusmeldung.
            Der Erfolgsstatus ist True, wenn die Registrierung erfolgreich
            war, andernfalls False.
    """
    user_id = user_id.strip()

    if len(user_id) < 3:
        return False, "Der Benutzername muss mindestens 3 Zeichen lang sein."
    if len(user_id) > 80:
        return False, "Der Benutzername darf höchstens 80 Zeichen lang sein."
    if len(password) < 10:
        return False, "Das Passwort muss mindestens 10 Zeichen lang sein."

    credits = os.urandom(16)
    key_hash = hash_password(password, credits)

    try:
        with get_connection() as connection:
            connection.execute(
                "INSERT INTO users (username, password_hash, credits, created_at) VALUES (?, ?, ?, ?)",
                (user_id, key_hash, credits),
            )
        return True, "Konto erstellt. Du kannst dich jetzt anmelden."
    except sqlite3.IntegrityError:
        return False, "Dieser Benutzername ist bereits vergeben."


def verify_user(username: str, password: str) -> bool:
    """
    Überprüfe die Anmeldedaten eines Benutzers.

    Lade den gespeicherten Passwort-Hash und den zugehörigen Salt-Wert
    aus der Datenbank. Berechne anschließend den Hash des eingegebenen
    Passworts und vergleiche beide Werte konstantzeitlich.

    Args:
        username: Der Benutzername des anzumeldenden Benutzers.
        password: Das eingegebene Passwort.

    Returns:
        bool: True, wenn Benutzername und Passwort übereinstimmen,
            andernfalls False.
    """
    with get_connection() as connection:
        row = connection.execute(
            "SELECT password_hash, salt FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()

    if row is None:
        return False

    stored_hash, salt = row
    candidate_hash = hash_password(password, salt)
    return hmac.compare_digest(stored_hash, candidate_hash)


# ---------------------------------------------------------------------------
# Agent-Aufruf
# ---------------------------------------------------------------------------


def ask_agent(question: str) -> str:
    """
    Sende eine Benutzerfrage an den FastAPI-Endpunkt des Immobilien-Agenten.

    Übermittle die Frage per HTTP-POST und verarbeite anschließend
    die Antwort des Servers. Behandle mögliche Verbindungs-, Timeout-
    und HTTP-Fehler.

    Args:
        question: Die vom Benutzer eingegebene Frage.

    Returns:
        str: Die Antwort des Agenten oder eine verständliche
            Fehlermeldung bei Problemen mit der Kommunikation.
    """
    try:
        response = requests.post(
            API_URL,
            json={"message": question},
            timeout=(5, 120),
        )
        response.raise_for_status()
        payload = response.json()

        # Entspricht der Antwortstruktur aus source/main.py.
        answer = payload.get("message des servers")
        if answer is None:
            # Fallback für den Fall, dass der Backend-Key später geändert wird.
            answer = payload.get("message", payload)

        if isinstance(answer, (dict, list)):
            return str(answer)
        return str(answer)

    except requests.exceptions.ConnectionError:
        return (
            "Der Agent-Server ist momentan nicht erreichbar. "
            f"Bitte prüfe, ob das Backend läuft und die API-Adresse stimmt: {API_URL}"
        )
    except requests.exceptions.Timeout:
        return "Die Anfrage hat zu lange gedauert. Bitte versuche es erneut."
    except requests.exceptions.HTTPError as exc:
        details = exc.response.text[:1000] if exc.response is not None else str(exc)
        return f"Der Agent-Server hat einen Fehler zurückgegeben: {details}"
    except (requests.exceptions.RequestException, ValueError) as exc:
        return f"Bei der Kommunikation mit dem Agent ist ein Fehler aufgetreten: {exc}"


# ---------------------------------------------------------------------------
# Streamlit-Oberfläche
# ---------------------------------------------------------------------------

# Konfiguriere die grundlegenden Einstellungen der Streamlit-Anwendung.
st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🏡",
    layout="centered",
)

# Zeige den Anwendungstitel und eine kurze Beschreibung an.
st.title("🏡 Immo-Agent")
st.caption("Melde dich an und stelle deine Fragen an den Immobilien-Agenten.")

# Initialisiere die Sitzungsvariablen, sofern diese noch nicht existieren.
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


def show_authentication() -> None:
    """
    Zeige die Anmelde- und Registrierungsoberfläche an.

    Stelle zwei Tabs bereit, über die sich bestehende Benutzer anmelden
    und neue Benutzer registrieren können. Aktualisiere bei erfolgreicher
    Anmeldung den Authentifizierungsstatus und starte die Anwendung neu.
    """
    login_tab, register_tab = st.tabs(["Anmelden", "Konto erstellen"])

    with login_tab:
        st.subheader("Willkommen zurück")
        with st.form("login_form"):
            username = st.text_input("Benutzername", key="login_username")
            password = st.text_input("Passwort", type="password", key="login_password")
            submitted = st.form_submit_button("Anmelden", use_container_width=True)

        if submitted:
            if verify_user(username, password):
                st.session_state.authenticated = True
                st.session_state.username = username.strip()
                st.session_state.chat_history = []
                st.rerun()
            else:
                st.error("Benutzername oder Passwort ist falsch.")

    with register_tab:
        st.subheader("Neues Konto")
        with st.form("register_form"):
            new_username = st.text_input("Benutzername", key="register_username")
            new_password = st.text_input(
                "Passwort (mindestens 10 Zeichen)",
                type="password",
                key="register_password",
            )
            confirm_password = st.text_input(
                "Passwort wiederholen",
                type="password",
                key="register_password_confirm",
            )
            register_submitted = st.form_submit_button(
                "Konto erstellen",
                use_container_width=True,
            )

        if register_submitted:
            if new_password != confirm_password:
                st.error("Die beiden Passwörter stimmen nicht überein.")
            else:
                success, message = register_user(new_username, new_password)
                (st.success if success else st.error)(message)


def show_chat() -> None:
    """
    Zeige die Chat-Oberfläche des Immobilien-Agenten an.

    Stelle eine Seitenleiste mit Benutzerinformationen und Funktionen
    zum Abmelden und Zurücksetzen des Chats bereit. Zeige anschließend
    den bisherigen Gesprächsverlauf an und verarbeite neue Benutzerfragen.
    """
    with st.sidebar:
        st.write(f"Angemeldet als **{st.session_state.username}**")
        st.caption("Deine Unterhaltung bleibt während dieser Sitzung erhalten.")

        # Melde den aktuellen Benutzer ab und lösche den Gesprächsverlauf.
        if st.button("Abmelden", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.username = ""
            st.session_state.chat_history = []
            st.rerun()

        # Setze ausschließlich den bisherigen Gesprächsverlauf zurück.
        if st.button("Chat zurücksetzen", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()

    st.subheader("Chat mit deinem Agenten")

    # Stelle den bisherigen Gesprächsverlauf dar.
    for item in st.session_state.chat_history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])

    # Erfasse eine neue Frage und sende sie an den Agenten.
    question = st.chat_input("Stelle deine Frage zum Thema Immobilien …")
    if question:
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Der Agent denkt nach …"):
                answer = ask_agent(question)
            st.markdown(answer)

        # Speichere die Antwort für die weitere Anzeige im Chat.
        st.session_state.chat_history.append({"role": "assistant", "content": answer})


# Entscheide anhand des Authentifizierungsstatus, welche Oberfläche
# dem Benutzer angezeigt werden soll.
if st.session_state.authenticated:
    show_chat()
else:
    show_authentication()
