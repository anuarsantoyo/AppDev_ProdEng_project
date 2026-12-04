"""
Stellt das Streamlit-Frontend für den Immobilien-Agenten bereit.

Die Anwendung bietet eine webbasierte Benutzeroberfläche, über die
Benutzerkonten registriert und authentifiziert werden können.
Nach erfolgreicher Anmeldung steht eine Chat-Oberfläche zur Verfügung,
über die Benutzer mit dem Immobilien-Agenten kommunizieren können.
Zusätzlich können Benutzer ihr Credit-Guthaben einsehen und aufladen.

Start:
    pip install streamlit requests
    streamlit run streamlit_app.py

Konfiguration (optional, empfohlen über Umgebungsvariablen oder Streamlit Secrets):
    AGENT_API_URL=http://127.0.0.1:8000/v1/chat/
    STREAMLIT_USERS_DB=users.sqlite3

Hinweise:
    - Registrierung und Authentifizierung erfolgen über das FastAPI-Backend.
    - Passwörter werden serverseitig mit PBKDF2-HMAC-SHA256 gehasht.
    - Der Gesprächsverlauf wird während der Streamlit-Sitzung gespeichert.
    - Für den produktiven Betrieb sollten HTTPS, eine dauerhafte und
      geschützte Datenbank sowie ein serverseitiges Benutzer- und
      Session-Management eingesetzt werden.
"""

from __future__ import annotations

import requests
import streamlit as st

# ---------------------------------------------------------------------------
# Anwendungskonfiguration
# ---------------------------------------------------------------------------

# Definiert den Titel der Streamlit-Anwendung.
APP_TITLE = "Immo-Agent"

# Definiert die Basisadresse des FastAPI-Backends.
BASE_URL = "http://127.0.0.1:8000/v1/"

# Definiert die Endpunkt-Adressen für Authentifizierung,
# Credit-Verwaltung und Chat-Kommunikation.
AUTH_API_URL = BASE_URL + "auth"
CREDIT_API_URL = BASE_URL + "credits"
CHAT_API_URL = BASE_URL + "chat"


# ---------------------------------------------------------------------------
# Agent-Aufruf
# ---------------------------------------------------------------------------


def ask_agent(question: str) -> str:
    """
    Übermittelt eine Benutzerfrage an den Immobilien-Agenten.

    Die Frage wird per HTTP-POST an den Chat-Endpunkt des FastAPI-Backends
    gesendet. Anschließend wird die Serverantwort verarbeitet und
    zurückgegeben. Mögliche Verbindungs-, Timeout- und HTTP-Fehler
    werden abgefangen und in verständliche Fehlermeldungen umgewandelt.

    Args:
        question (str): Die vom Benutzer eingegebene Frage.

    Returns:
        str: Die Antwort des Agenten oder eine verständliche
            Fehlermeldung bei Problemen mit der Kommunikation.
    """
    try:
        # Übermittelt die Benutzerfrage an den Chat-Endpunkt.
        response = requests.post(
            CHAT_API_URL,
            json={"message": question},
            timeout=(5, 120),
        )

        # Löst eine Ausnahme aus, falls der Server einen HTTP-Fehler meldet.
        response.raise_for_status()
        payload = response.json()

        # Liest die Antwort entsprechend der aktuellen Backend-Struktur aus.
        answer = payload.get("message des servers")

        if answer is None:
            # Verwendet einen alternativen Schlüssel, falls sich
            # die Antwortstruktur des Backends zukünftig ändern sollte.
            answer = payload.get("message", payload)

        # Wandelt komplexe Antwortobjekte in Zeichenketten um.
        if isinstance(answer, (dict, list)):
            return str(answer)

        return str(answer)

    except requests.exceptions.ConnectionError:
        # Behandelt den Fall, dass das Backend nicht erreichbar ist.
        return (
            "Der Agent-Server ist momentan nicht erreichbar. "
            f"Bitte prüfe, ob das Backend läuft und die API-Adresse stimmt: {CHAT_API_URL}"
        )

    except requests.exceptions.Timeout:
        # Behandelt Zeitüberschreitungen bei der Serveranfrage.
        return "Die Anfrage hat zu lange gedauert. Bitte versuche es erneut."

    except requests.exceptions.HTTPError as exc:
        # Gibt die vom Backend übermittelte Fehlermeldung zurück.
        details = exc.response.text[:1000] if exc.response is not None else str(exc)
        return f"Der Agent-Server hat einen Fehler zurückgegeben: {details}"

    except (requests.exceptions.RequestException, ValueError) as exc:
        # Behandelt weitere Kommunikationsfehler und ungültige JSON-Antworten.
        return f"Bei der Kommunikation mit dem Agent ist ein Fehler aufgetreten: {exc}"


# ---------------------------------------------------------------------------
# Streamlit-Oberfläche
# ---------------------------------------------------------------------------

# Konfiguriert die grundlegenden Einstellungen der Streamlit-Anwendung.
st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🏡",
    layout="centered",
)

# Zeigt den Anwendungstitel und eine kurze Beschreibung an.
st.title("🏡 Immo-Agent")
st.caption("Melde dich an und stelle deine Fragen an den Immobilien-Agenten.")

# Initialisiert die Sitzungsvariablen, sofern diese noch nicht existieren.
# Dadurch bleiben Benutzerinformationen und Chatverlauf während
# einer Streamlit-Sitzung erhalten.
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# ---------------------------------------------------------------------------
# Authentifizierung
# ---------------------------------------------------------------------------


def show_authentication() -> None:
    """
    Zeigt die Anmelde- und Registrierungsoberfläche an.

    Die Oberfläche besteht aus zwei Tabs. Im Anmeldebereich können sich
    bestehende Benutzer mit ihrer E-Mail-Adresse und ihrem Passwort
    authentifizieren. Im Registrierungsbereich können neue Benutzerkonten
    erstellt werden.

    Bei erfolgreicher Anmeldung werden der Authentifizierungsstatus
    und die Benutzerinformationen in der Streamlit-Sitzung gespeichert.

    Die Kommunikation mit dem Authentifizierungsserver erfolgt über
    die entsprechenden FastAPI-Endpunkte.
    """
    # Erstellt separate Tabs für Anmeldung und Registrierung.
    login_tab, register_tab = st.tabs(["Anmelden", "Konto erstellen"])

    # -----------------------------------------------------------------------
    # Benutzeranmeldung
    # -----------------------------------------------------------------------

    with login_tab:
        st.subheader("Willkommen zurück")

        # Erstellt ein Formular zur Eingabe der Anmeldedaten.
        with st.form("login_form"):
            email = st.text_input(
                "E-Mail-Adresse",
                key="login_email",
            )

            password = st.text_input(
                "Passwort",
                type="password",
                key="login_password",
            )

            submitted = st.form_submit_button(
                "Anmelden",
                use_container_width=True,
            )

        # Verarbeitet die Anmeldung nach dem Absenden des Formulars.
        if submitted:
            try:
                # Übermittelt die Anmeldedaten an den Sign-in-Endpunkt.
                response = requests.post(
                    f"{AUTH_API_URL}/signin",
                    json={
                        "email": email,
                        "password": password,
                    },
                    timeout=10,
                )

                if response.status_code == 200:
                    # Speichert den Authentifizierungsstatus und die
                    # Benutzerinformationen in der aktuellen Sitzung.
                    st.session_state.authenticated = True
                    st.session_state.username = response.json()["email"]
                    st.session_state.chat_history = []

                    # Aktualisiert die Oberfläche nach erfolgreicher Anmeldung.
                    st.rerun()

                else:
                    # Informiert den Benutzer über ungültige Anmeldedaten.
                    st.error("E-Mail-Adresse oder Passwort ist falsch.")

            except requests.exceptions.RequestException:
                # Behandelt Verbindungsprobleme mit dem Backend.
                st.error("Der Authentifizierungsserver ist nicht erreichbar.")

    # -----------------------------------------------------------------------
    # Benutzerregistrierung
    # -----------------------------------------------------------------------

    with register_tab:
        st.subheader("Neues Konto")

        # Erstellt ein Formular zur Registrierung eines neuen Benutzers.
        with st.form("register_form"):
            new_email = st.text_input(
                "E-Mail-Adresse",
                key="register_email",
            )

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

        # Verarbeitet die Registrierung nach dem Absenden des Formulars.
        if register_submitted:
            # Überprüft, ob beide eingegebenen Passwörter übereinstimmen.
            if new_password != confirm_password:
                st.error("Die beiden Passwörter stimmen nicht überein.")

            else:
                try:
                    # Übermittelt die Registrierungsdaten an den Sign-up-Endpunkt.
                    response = requests.post(
                        f"{AUTH_API_URL}/signup",
                        json={
                            "email": new_email,
                            "password": new_password,
                        },
                        timeout=10,
                    )

                    if response.status_code == 201:
                        # Bestätigt die erfolgreiche Registrierung.
                        st.success(response.json()["message"])

                    else:
                        # Liest die Fehlermeldung aus der Serverantwort aus.
                        error_message = response.json().get(
                            "detail",
                            "Registrierung fehlgeschlagen.",
                        )
                        st.error(error_message)

                except requests.exceptions.RequestException:
                    # Behandelt Verbindungsprobleme mit dem Backend.
                    st.error("Der Authentifizierungsserver ist nicht erreichbar.")


# ---------------------------------------------------------------------------
# Chat-Oberfläche
# ---------------------------------------------------------------------------


def show_chat() -> None:
    """
    Zeigt die Chat-Oberfläche des Immobilien-Agenten an.

    Die Seitenleiste stellt Benutzerinformationen sowie Funktionen
    zum Abmelden, Zurücksetzen des Chats und Verwalten des Credit-Guthabens
    bereit.

    Im Hauptbereich wird der bisherige Gesprächsverlauf dargestellt.
    Neue Benutzerfragen werden an den Immobilien-Agenten übermittelt.
    Die Antworten des Agenten werden anschließend im Gesprächsverlauf
    gespeichert und angezeigt.
    """

    # -----------------------------------------------------------------------
    # Seitenleiste und Benutzerverwaltung
    # -----------------------------------------------------------------------

    with st.sidebar:
        # Zeigt die Informationen des angemeldeten Benutzers an.
        st.write(f"Angemeldet als **{st.session_state.username}**")
        st.caption("Deine Unterhaltung bleibt während dieser Sitzung erhalten.")

        # -------------------------------------------------------------------
        # Abmeldung
        # -------------------------------------------------------------------

        # Meldet den Benutzer ab und löscht die Sitzungsdaten des Chats.
        if st.button("Abmelden", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.username = ""
            st.session_state.chat_history = []

            # Aktualisiert die Oberfläche und zeigt den Anmeldebereich an.
            st.rerun()

        # -------------------------------------------------------------------
        # Chat zurücksetzen
        # -------------------------------------------------------------------

        # Löscht ausschließlich den bisherigen Gesprächsverlauf.
        if st.button("Chat zurücksetzen", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()

        # -------------------------------------------------------------------
        # Credit-Guthaben aufladen
        # -------------------------------------------------------------------

        # Lädt das Guthaben des angemeldeten Benutzers um die
        # im Backend konfigurierte Standardanzahl an Credits auf.
        if st.button("500 Credits aufladen", use_container_width=True):
            try:
                # Übermittelt die Benutzerkennung an den Top-up-Endpunkt.
                response = requests.post(
                    f"{CREDIT_API_URL}/topup",
                    json={"user_id": st.session_state.username},
                    timeout=10,
                )

                if response.status_code == 200:
                    # Zeigt die Bestätigung des Backends an.
                    st.success(response.json()["message"])

                else:
                    # Zeigt den zurückgegebenen HTTP-Fehler an.
                    st.error(f"Fehler {response.status_code}: {response.text}")

            except requests.exceptions.RequestException:
                # Behandelt Kommunikationsprobleme mit dem Backend.
                st.error("Der Authentifizierungsserver ist nicht erreichbar.")

        # -------------------------------------------------------------------
        # Credit-Guthaben anzeigen
        # -------------------------------------------------------------------

        # Ruft das aktuelle Credit-Guthaben des Benutzers ab.
        if st.button("Credit-Guthaben anzeigen", use_container_width=True):
            try:
                # Fordert das Guthaben über den Usage-Endpunkt an.
                response = requests.get(
                    f"{CREDIT_API_URL}/usage",
                    params={"user_id": st.session_state.username},
                    timeout=10,
                )

                # Überprüft den HTTP-Statuscode der Serverantwort.
                response.raise_for_status()
                payload = response.json()

                # Zeigt das verfügbare Guthaben an.
                st.success(f"Dein aktuelles Guthaben: {payload['credits']} Credits")

            except requests.exceptions.HTTPError as exc:
                # Unterscheidet zwischen einem nicht gefundenen Benutzer
                # und anderen HTTP-Fehlern.
                if exc.response is not None and exc.response.status_code == 404:
                    st.error("Benutzer wurde nicht gefunden.")
                else:
                    st.error("Fehler beim Abrufen des Credit-Guthabens.")

            except requests.exceptions.RequestException:
                # Behandelt Verbindungsprobleme mit dem Backend.
                st.error("Der Authentifizierungsserver ist nicht erreichbar.")

    # -----------------------------------------------------------------------
    # Chatverlauf und Nachrichtenverarbeitung
    # -----------------------------------------------------------------------

    st.subheader("Chat mit deinem Agenten")

    # Durchläuft den gespeicherten Gesprächsverlauf und stellt
    # Benutzer- sowie Agentennachrichten in der Chat-Oberfläche dar.
    for item in st.session_state.chat_history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])

    # Ermöglicht die Eingabe einer neuen Frage über das Chat-Eingabefeld.
    question = st.chat_input("Stelle deine Frage zum Thema Immobilien …")

    if question:
        # Speichert die neue Benutzernachricht im Gesprächsverlauf.
        st.session_state.chat_history.append({"role": "user", "content": question})

        # Zeigt die eingegebene Frage in der Chat-Oberfläche an.
        with st.chat_message("user"):
            st.markdown(question)

        # Übermittelt die Frage an den Agenten und zeigt das Ergebnis an.
        with st.chat_message("assistant"):
            with st.spinner("Der Agent denkt nach …"):
                answer = ask_agent(question)

            st.markdown(answer)

        # Speichert die Antwort des Agenten für die weitere Anzeige
        # innerhalb der aktuellen Streamlit-Sitzung.
        st.session_state.chat_history.append({"role": "assistant", "content": answer})


# ---------------------------------------------------------------------------
# Steuerung der Anwendung
# ---------------------------------------------------------------------------

# Entscheidet anhand des gespeicherten Authentifizierungsstatus,
# welcher Anwendungsbereich dem Benutzer angezeigt werden soll.
if st.session_state.authenticated:
    show_chat()
else:
    show_authentication()
