"""
Definiert zentrale Konfigurationswerte für die Anwendung.

Enthält Konstanten für die Passwort-Hashfunktion und die
standardmäßige Anzahl an Credits, die neuen Benutzerkonten
zugewiesen werden.
"""

# Legt die Anzahl der Iterationen für die PBKDF2-Passwort-Hashfunktion fest.
PBKDF2_ITERATIONS = 310_000
"""Anzahl der Iterationen, die bei der Passwort-Hashfunktion verwendet werden."""

# Legt das anfängliche Credit-Guthaben für neue Benutzerkonten fest.
DEFAULT_CREDITS = 500
"""Standardmäßige Anzahl an Credits, die neuen Benutzern gutgeschrieben werden."""
