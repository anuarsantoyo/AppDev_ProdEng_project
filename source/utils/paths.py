"""
Definiert zentrale Verzeichnispfade für das Projekt.

Ermittelt das Projekt-Root-Verzeichnis und stellt daraus abgeleitete
Pfade zu den Quellcode-, Daten- und Konfigurationsdateien bereit.
Die Pfade werden mithilfe von pathlib plattformunabhängig verwaltet.
"""

from pathlib import Path

# Ermittelt das Projekt-Root-Verzeichnis anhand des Speicherorts
# dieser Datei. parents[2] verweist auf das übergeordnete Projektverzeichnis.
BASE_DIR = Path(__file__).resolve().parents[2]

# Definiert die zentralen Projektverzeichnisse.
SOURCE_DIR = BASE_DIR / "source"
"""Pfad zum Verzeichnis mit den Quellcodedateien des Projekts."""

DATA_DIR = BASE_DIR / "data"
"""Pfad zum Verzeichnis für persistente Daten und Datenbankdateien."""

# Definiert den Pfad zur zentralen Konfigurationsdatei.
CONFIG_DIR = BASE_DIR / "config.py"
"""Pfad zur zentralen Konfigurationsdatei des Projekts."""

# Definiert den Speicherort der SQLite-Datenbank.
DATABASE_PATH = DATA_DIR / "app.db"
"""Vollständiger Pfad zur SQLite-Datenbankdatei."""
