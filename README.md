# House Hunt Agent

Der House Hunt Agent schätzt den Verkaufspreis einer Immobilie anhand ihrer Merkmale und beantwortet Fragen rund um Wohneigentum anhand ausgewählter Dokumente. Die Anwendung entstand als Teamprojekt. Beide Funktionen sind über einen Streamlit-Chat erreichbar.

## Demo

**Hauspreis schätzen.** Die folgende Anfrage verwendet die 13 Eingabefelder der trainierten Pipeline. Flächen sind in square feet angegeben.

```text
Bitte schätze den Verkaufspreis in US-Dollar.
GrLivArea=2000, LotArea=8000, YearBuilt=2005, TotalBsmtSF=1000,
FullBath=2, HalfBath=1, BedroomAbvGr=3, GarageCars=2, Fireplaces=1,
OverallQual=7, Neighborhood=CollgCr, HouseStyle=2Story, CentralAir=Y
```

Das lokal getestete Preis-Tool lieferte für diesen Datensatz rund **234.063 US-Dollar**. Das ist eine einzelne Modellschätzung. Eine systematische Auswertung auf separaten Testdaten steht noch aus.

**In Dokumenten suchen.** Frage im Chat „Worum geht es in IRS Publication 523?“. Die Dokumentsuche ruft passende Abschnitte aus dem lokalen PDF-Bestand ab. Der Agent nutzt die Treffer als Kontext für seine Antwort.

## Architektur

```mermaid
flowchart LR
    UI[Streamlit mit Anmeldung] --> API[FastAPI]
    API --> Agent[Agent-Loop]
    Agent <--> LLM[Chatmodell über OpenRouter]
    Agent --> MCP[MCP-Server]
    MCP --> Price[predict_price]
    MCP --> Search[search_knowledge]
    Price --> Model[scikit-learn-Pipeline]
    Search --> Index[ChromaDB]
```

| Baustein | Aufgabe |
| --- | --- |
| [Streamlit-Oberfläche](frontend/app.py) | Bietet Registrierung, Anmeldung, Chat und die Verwaltung des Credit-Guthabens. |
| [FastAPI](source/main.py) | Bietet Endpunkte für Registrierung, Anmeldung und Credits. Validiert das Feld `message` mit Pydantic und leitet `POST /v1/chat/` an den Agenten weiter. |
| [Agent-Loop](source/agent.py) | Übergibt dem Chatmodell die verfügbaren Tools, ruft die angeforderten Tools auf und verarbeitet deren Ergebnisse in höchstens fünf Runden. |
| [MCP-Server](source/mcp_server.py) | Stellt `predict_price` und `search_knowledge` als Tools bereit. |
| [ML-Notebook](notebooks/notebook_01_ml.ipynb) | Liest die Tabelle `houses` aus der SQLite-Datenbank und trainiert eine scikit-learn-Pipeline aus Vorverarbeitung und linearer Regression auf `SalePrice`. |
| [RAG-Notebook](notebooks/notebook_02_RAG.ipynb) und [Dokumentsuche](source/functions.py) | Das Notebook extrahiert PDF-Text mit pypdf, teilt ihn in Abschnitte und indexiert die Embeddings in ChromaDB. Die Suche bildet zur Laufzeit ein Embedding der Frage und holt bis zu drei passende Textstellen. |

## Lokaler Schnellstart

Die Anleitung bezieht sich auf den Branch `develop`. Verwende Python 3.13 und führe die Terminalbefehle im Projektordner aus. Für Chat und Embeddings benötigst du einen OpenRouter-API-Schlüssel mit Zugriff auf die im Projekt verwendeten Modelle.

### 1. Python-Umgebung einrichten

**macOS oder Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**Windows mit PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Lege beim ersten Start aus [`.env.example`](.env.example) eine lokale Datei `.env` im Projektordner an. Trage dort deinen OpenRouter-Schlüssel als `OPENAI_API_KEY` ein. Die Datei `.env` ist für die lokale Nutzung vorgesehen und wird von Git ignoriert.

### 2. Modell und Dokumentindex vorbereiten

Wähle in VS Code für beide Notebooks den Python-Kernel aus `.venv`. Als Arbeitsordner des Notebook-Kernels muss `notebooks` eingestellt sein, damit die relativen Pfade auf den Projektordner zeigen. Mit `Path.cwd()` kannst du den Arbeitsordner in einer Notebook-Zelle prüfen.

1. Führe im [ML-Notebook](notebooks/notebook_01_ml.ipynb) die Zellen bis einschließlich **Joblib** aus. Die Daten kommen aus `data/app.db`. Die trainierte Pipeline wird als `data/price_model.joblib` gespeichert.
2. Führe im [RAG-Notebook](notebooks/notebook_02_RAG.ipynb) die Zellen bis einschließlich der PDF-Indexierung aus. Die PDFs liegen in `data/rag_docs`. Der Schritt erstellt die ChromaDB-Sammlung `pdf_documents` unter `notebooks/chroma_db`.

Modell und Index werden lokal erzeugt. Wenn sie bereits vorhanden sind, kannst du sie für den Start weiterverwenden.

### 3. Anwendung starten

Öffne drei Terminals im Projektordner und aktiviere die virtuelle Umgebung in jedem Terminal. Starte die Prozesse in der folgenden Reihenfolge.

**Terminal 1 · MCP-Server**

```bash
python -m uvicorn source.mcp_server:app --port 8001
```

**Terminal 2 · FastAPI**

```bash
python -m uvicorn source.main:app --port 8000
```

**Terminal 3 · Streamlit**

```bash
python -m streamlit run frontend/app.py
```

Der [Streamlit-Chat](http://127.0.0.1:8501) ist die Oberfläche für die Demo. Registriere dich zuerst und melde dich anschließend an. Unter [FastAPI /docs](http://127.0.0.1:8000/docs) kannst du `POST /v1/chat/` auch direkt testen. Der Agent erreicht den lokalen MCP-Server unter `http://127.0.0.1:8001/mcp`.

Wenn der MCP-Server nach einem Pull bereits läuft, starte ihn neu, damit er den aktualisierten Python-Code lädt. Falls `predict_price` die Modelldatei nicht findet, prüfe, ob das ML-Notebook die Pipeline im Projektordner unter `data/price_model.joblib` gespeichert hat.

## API und lokale Daten

| Methode und Pfad | Funktion |
| --- | --- |
| `GET /v1/health` | Prüft, ob die API erreichbar ist. |
| `POST /v1/auth/signup` | Legt ein Konto an. |
| `POST /v1/auth/signin` | Prüft die Anmeldedaten. |
| `POST /v1/chat/` | Übergibt `message` an den Agenten. |
| `GET /v1/credits/usage` | Ruft das verfügbare Guthaben eines Kontos ab. |
| `POST /v1/credits/topup` | Schreibt dem Konto Credits gut. |

Die Credit-Funktionen verwalten Guthaben und Aufladungen. Eine Abrechnung von Chat- und Tool-Aufrufen ist noch offen.

FastAPI und das ML-Notebook nutzen dieselbe SQLite-Datei unter `data/app.db`. Sie enthält die Tabelle `houses` für das Modelltraining. FastAPI speichert darin auch Konten, Guthaben und Nutzungsprotokolle. Verwende für eine öffentliche Demo eine Datenbank mit Trainingsdaten und leeren Konto- und Nutzungstabellen.
