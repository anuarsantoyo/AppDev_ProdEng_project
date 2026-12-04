"""Utilities for password validation."""

import re


def has_valid_length(password: str) -> bool:
    """Check whether a password has a valid length.

    Args:
        password: The password to check.

    Returns:
        True if the password contains between 8 and 16 characters.
    """
    return 8 <= len(password) <= 16


def contains_uppercase(password: str) -> bool:
    """Check whether a password contains an uppercase letter.

    Args:
        password: The password to check.

    Returns:
        True if at least one uppercase letter is present.
    """
    return bool(re.search(r"[A-Z]", password))


def contains_lowercase(password: str) -> bool:
    """Check whether a password contains a lowercase letter.

    Args:
        password: The password to check.

    Returns:
        True if at least one lowercase letter is present.
    """
    return bool(re.search(r"[a-z]", password))


def contains_digit(password: str) -> bool:
    """Check whether a password contains a digit.

    Args:
        password: The password to check.

    Returns:
        True if at least one digit is present.
    """
    return bool(re.search(r"\d", password))


def contains_special_character(password: str) -> bool:
    """Check whether a password contains a special character.

    Args:
        password: The password to check.

    Returns:
        True if at least one special character is present.
    """
    return bool(re.search(r"[^a-zA-Z0-9]", password))


def get_password_validation_errors(
    password: str,
) -> list[str]:
    """Return all validation errors for a password.

    Args:
        password: The password to validate.

    Returns:
        A list of validation error messages.
        An empty list indicates a valid password.
    """
    if not isinstance(password, str):
        return ["Password must be a string."]

    errors = []

    if not has_valid_length(password):
        errors.append("Password must contain between 8 and 16 characters.")

    if not contains_uppercase(password):
        errors.append("At least one uppercase letter is required.")

    if not contains_lowercase(password):
        errors.append("At least one lowercase letter is required.")

    if not contains_digit(password):
        errors.append("At least one digit is required.")

    if not contains_special_character(password):
        errors.append("At least one special character is required.")

    return errors


def is_valid_password(password: str) -> bool:
    """Check whether a password fulfills all requirements.

    Args:
        password: The password to validate.

    Returns:
        True if all requirements are fulfilled, otherwise False.
    """
    return not get_password_validation_errors(password)
