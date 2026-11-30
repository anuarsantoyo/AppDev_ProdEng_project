# House Hunt Agent

Der House Hunt Agent soll Hauskäufer dabei unterstützen, den Angebotspreis einer Immobilie einzuordnen und Fragen rund um Wohneigentum anhand von Dokumenten zu beantworten.

Das Projekt wird schrittweise entwickelt. Dieser README beschreibt den **tatsächlich vorhandenen Implementierungsstand**. Geplante Funktionen werden ausdrücklich als nächste Schritte gekennzeichnet.

## Projektstatus

| Bereich | Aktueller Stand |
|---|---|
| ML-Modell | Trainingsansatz in `notebook_01_ml.ipynb` implementiert; Pipeline wird als `price_model.joblib` gespeichert |
| RAG | Prototyp in `notebook_02_RAG.ipynb`; noch in Arbeit |
| ChromaDB | Persistente ChromaDB-Collection wird im RAG-Prototyp erstellt und für die Ähnlichkeitssuche verwendet. |
| Embeddings | Aktuell über OpenRouter mit `google/gemini-embedding-001` |
| LLM-Antwort | Kontextbasierte Antwort über `google/gemini-2.5-flash` |
| FastAPI | Minimale Anwendung in `source/main.py` mit einem Hello-World-Endpunkt |
| MCP-Server, Agent-Loop, Authentifizierung und Credits | Noch nicht implementiert |

## Projektstruktur

Die bisher bekannten Dateien und Verzeichnisse sind:

```text
AppDev_ProdEng_project/
├── data/
│   ├── app.db
│   └── rag_docs/
│       ├── irs_pub_523.pdf
│       ├── irs_pub_530.pdf
│       └── irs_pub_936.pdf
│
├── docs/
│   ├── ROADMAP.md
│   ├── STUDENT_INSTRUCTIONS_DE.md
│   └── STUDENT_INSTRUCTIONS.md
│
├── notebooks/
│   ├── notebook_01_ml.ipynb
│   └── notebook_02_RAG.ipynb
│
├── source/
│   └── main.py
│
├── .env
├── .env.example
├── .gitignore
└── requirements.txt
```

## Schnellstart

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

**macOS / Linux:**
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Umgebungsvariablen

Das RAG-Notebook lädt die `.env`-Datei aus dem Projekt-Root:

```python
load_dotenv(ROOT / ".env")
```

Der OpenAI-kompatible Client verwendet OpenRouter als `base_url`. Für die Nutzung der Embedding- und Chat-Modelle wird ein gültiger OpenRouter-API-Key benötigt.

Eine Vorlage für die benötigten Umgebungsvariablen befindet sich in `.env.example`. Kopiere diese Datei nach `.env` und trage dort deinen persönlichen API-Key ein.

Die `.env`-Datei enthält vertrauliche Zugangsdaten und darf nicht ins Repository committed werden.

## 1. ML-Modell – Notebook `notebook_01_ml.ipynb`

Das erste Notebook lädt die Hausdaten aus einer SQLite-Datenbank, untersucht den Datensatz, erstellt eine scikit-learn-Pipeline, trainiert eine lineare Regression und speichert die trainierte Pipeline mit joblib.

### Datenquelle

- Datenbank: `data/app.db`
- Tabelle: `houses`
- Laden der Daten mit pandas und `pd.read_sql`
- Zielvariable: `SalePrice`

Der Datenbankpfad wird im Notebook relativ zum aktuellen Arbeitsverzeichnis bestimmt:

```python
db_path = Path.cwd().parent / "data" / "app.db"
```

Nach dem Laden werden unter anderem Spalten, Datentypen und fehlende Werte untersucht.

Das Notebook muss aktuell aus dem Verzeichnis `notebooks/` gestartet werden, damit der relative Datenbankpfad korrekt aufgelöst wird.

### Vorverarbeitung und Training

Im Notebook werden folgende scikit-learn-Bausteine verwendet:

- `Pipeline`
- `ColumnTransformer`
- `SimpleImputer`
- `OneHotEncoder` !!! Hier aktuell OrdinalEncoder
- `StandardScaler`
- `LinearRegression`

Die kategoriale Teil-Pipeline ersetzt fehlende Werte durch den häufigsten Wert der jeweiligen Spalte und kodiert die Kategorien anschließend mithilfe des OneHotEncoder. Unbekannte Kategorien werden entsprechend der Einstellung handle_unknown behandelt.

Anschließend werden die Verarbeitungsschritte und das Regressionsmodell in einer Pipeline kombiniert. Die Pipeline wird mit den Hausmerkmalen als Eingabe (`X`) und `SalePrice` als Zielwert (`y`) trainiert.

### Gespeichertes Modell

Die trainierte Pipeline wird neben der SQLite-Datenbank gespeichert:

```text
data/price_model.joblib
```

Im Notebook wird dafür folgender Dateiname verwendet:

```python
model_path = db_path.parent / "price_model.joblib"
joblib.dump(pipe, model_path)
```

**Aktueller Umfang:** Das Notebook trainiert und speichert die Pipeline. Eine separate, produktiv nutzbare `predict_price()`-Schnittstelle, eine dokumentierte Vorhersageauswertung und die Einbindung in einen Agenten sind noch nicht umgesetzt.


## 2. RAG – Notebook `notebook_02_RAG.ipynb` (in Arbeit)

Die Implementierung der Retrieval-Augmented-Generation (RAG) befindet sich derzeit in Entwicklung.

Weitere Informationen zur Funktionsweise und den verwendeten Technologien werden ergänzt, sobald die Implementierung abgeschlossen ist.

## 3. FastAPI – `source/main.py`

Das Projekt enthält bereits eine minimale FastAPI-Anwendung.

Aktuell stellt sie einen GET-Endpunkt unter `/` bereit,
der eine einfache JSON-Nachricht zurückgibt:

```python
@app.get("/")
def read_root():
    return {"message": "Hello World"}
```

## Verwendete Technologien

| Bereich | Technologie |
|---|---|
| Programmiersprache | Python |
| Datenverarbeitung | pandas |
| Datenbank | SQLite |
| Machine Learning | scikit-learn |
| Modellpersistierung | joblib |
| PDF-Text-Extraktion | pypdf |
| Embedding- und Chat-API | OpenRouter (OpenAI-kompatible API) |
| Embedding-Modell | `google/gemini-embedding-001` |
| Chat-Modell | `google/gemini-2.5-flash` |
| Vektor-Datenbank | ChromaDB |
| API-Grundgerüst | FastAPI |
