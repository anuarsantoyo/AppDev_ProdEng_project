"""
Stellt die REST-API für Benutzerverwaltung, Authentifizierung,
Chat-Funktionalität und Credit-Verwaltung bereit.

Die API basiert auf FastAPI und verwendet Pydantic-Modelle
zur Validierung eingehender Anfragen.

Zusätzlich werden erfolgreiche Benutzerregistrierungen und
Anmeldungen über das Nutzungsprotokoll erfasst.
"""

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from config import DEFAULT_CREDITS
from source.agent import start_agent_get_result
from source.auth import register_user, verify_user
from source.credits import add_credits, get_user_credits
from source.usage import log_usage

# Initialisiert die FastAPI-Anwendung.
app = FastAPI()


class UserRegistration(BaseModel):
    """Definiert die erforderlichen Daten für eine Benutzerregistrierung."""

    email: str
    password: str


class UserLogin(BaseModel):
    """Definiert die erforderlichen Daten für die Benutzeranmeldung."""

    email: str
    password: str


class AnyQuestion(BaseModel):
    """Enthält eine Nachricht, die an den Chat-Agenten übermittelt wird."""

    message: str


class User(BaseModel):
    """Enthält die eindeutige Kennung eines Benutzers."""

    user_id: str


@app.get("/")
def read_root():
    """
    Gibt eine Begrüßungsnachricht zurück.

    Returns:
        dict: Eine Nachricht zur Bestätigung der Erreichbarkeit der API.
    """
    return {"message": "Hello World"}


@app.get("/v1/health")
async def health_check():
    """
    Überprüft den Gesundheitszustand der API.

    Returns:
        JSONResponse: Eine JSON-Antwort mit dem Status "healthy"
            und dem HTTP-Statuscode 200.
    """
    return JSONResponse(
        content={"status": "healthy"},
        status_code=status.HTTP_200_OK,
    )


@app.post("/v1/auth/signup", status_code=status.HTTP_201_CREATED)
async def signup(user: UserRegistration):
    """
    Registriert einen neuen Benutzer.

    Die übermittelten Benutzerdaten werden an die Registrierungsfunktion
    weitergegeben. Bei einem Fehler wird eine passende HTTP-Ausnahme
    ausgelöst.

    Bei erfolgreicher Registrierung wird zusätzlich ein Nutzungseintrag
    mit dem Ereignistyp "register" und dem Wert 0 protokolliert.

    Args:
        user (UserRegistration): E-Mail-Adresse und Passwort des Benutzers.

    Returns:
        dict: Bestätigung der erfolgreichen Registrierung.

    Raises:
        HTTPException: Statuscode 409, wenn der Benutzer bereits registriert ist.
        HTTPException: Statuscode 400 bei einem anderen Registrierungsfehler.
    """
    success, message = register_user(user.email, user.password)

    if not success:
        # Unterscheidet zwischen einer bereits vorhandenen Registrierung
        # und anderen möglichen Registrierungsfehlern.
        if "bereits registriert" in message:
            raise HTTPException(
                status_code=409,
                detail=message,
            )

        raise HTTPException(
            status_code=400,
            detail=message,
        )
    else:
        # Protokolliert die erfolgreiche Registrierung des Benutzers.
        log_usage(user.email, "register", 0)

    return {
        "success": True,
        "message": message,
    }


@app.post("/v1/auth/signin")
async def signin(user: UserLogin):
    """
    Authentifiziert einen bestehenden Benutzer.

    Die übermittelten Anmeldedaten werden überprüft.
    Bei erfolgreicher Authentifizierung wird zusätzlich ein
    Nutzungseintrag mit dem Ereignistyp "login" und dem Wert 0
    protokolliert.

    Args:
        user (UserLogin): Anmeldedaten mit E-Mail-Adresse und Passwort.

    Returns:
        dict: Bestätigung der erfolgreichen Anmeldung und die
            normalisierte E-Mail-Adresse des Benutzers.

    Raises:
        HTTPException: Statuscode 401, wenn die Anmeldedaten ungültig sind.
    """
    success = verify_user(user.email, user.password)

    if not success:
        raise HTTPException(
            status_code=401,
            detail="E-Mail-Adresse oder Passwort ist falsch.",
        )
    else:
        # Protokolliert die erfolgreiche Anmeldung des Benutzers.
        log_usage(user.email, "login", 0)

    return {
        "success": True,
        "email": user.email.strip(),
        "message": "Anmeldung erfolgreich.",
    }


@app.post("/v1/chat/")
async def question(msg: AnyQuestion):
    """
    Übermittelt eine Frage an den Chat-Agenten.

    Der Agent verarbeitet die Nachricht asynchron und liefert
    das Ergebnis der Verarbeitung zurück.

    Args:
        msg (AnyQuestion): Enthält die Nachricht des Benutzers.

    Returns:
        dict: Die Antwort des Chat-Agenten unter dem Schlüssel
            "message des servers".
    """
    result = await start_agent_get_result(msg.message)

    return {"message des servers": result}


@app.get("/v1/credits/usage")
async def get_usage(user_id: str):
    """
    Ruft das aktuelle Credit-Guthaben eines Benutzers ab.

    Args:
        user_id (str): Eindeutige Kennung des Benutzers.

    Returns:
        dict: Benutzerkennung und verfügbares Credit-Guthaben.

    Raises:
        HTTPException: Statuscode 404, wenn der Benutzer nicht existiert.
    """
    credits = get_user_credits(user_id)

    if credits is None:
        raise HTTPException(
            status_code=404,
            detail="Benutzer wurde nicht gefunden.",
        )

    return {
        "success": True,
        "username": user_id,
        "credits": credits,
    }


@app.post("/v1/credits/topup")
async def topup_credits(data: User):
    """
    Lädt das Credit-Guthaben eines Benutzers auf.

    Die Anzahl der gutgeschriebenen Credits wird über die
    Konstante DEFAULT_CREDITS festgelegt.

    Args:
        data (User): Enthält die Kennung des Benutzers,
            dessen Guthaben aufgeladen werden soll.

    Returns:
        dict: Bestätigung der erfolgreichen Aufladung einschließlich
            der gutgeschriebenen Credit-Anzahl.

    Raises:
        HTTPException: Statuscode 404, wenn der Benutzer nicht existiert
            oder das Guthaben nicht aufgeladen werden konnte.
    """
    success = add_credits(data.user_id, DEFAULT_CREDITS)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Benutzer wurde nicht gefunden.",
        )

    return {
        "success": True,
        "message": (f"{data.user_id} wurden {DEFAULT_CREDITS} Credits gutgeschrieben."),
    }
