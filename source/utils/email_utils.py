"""Utilities for validating and normalizing email addresses."""

import re


def normalize_email(email: str) -> str:
    """Remove leading and trailing whitespace from an email address.

    Args:
        email: The email address to normalize.

    Returns:
        The normalized email address.
    """
    return email.strip()


def contains_whitespace(value: str) -> bool:
    """Check whether a string contains whitespace characters.

    Args:
        value: The string to check.

    Returns:
        True if whitespace is present, otherwise False.
    """
    return bool(re.search(r"\s", value))


def has_consecutive_dots(value: str) -> bool:
    """Check whether a string contains consecutive dots.

    Args:
        value: The string to check.

    Returns:
        True if consecutive dots are present, otherwise False.
    """
    return ".." in value


def is_valid_local_part(local_part: str) -> bool:
    """Validate the local part of an email address.

    Args:
        local_part: The part before the @ symbol.

    Returns:
        True if the local part has a valid basic structure.
    """
    if not local_part or len(local_part) > 64:
        return False

    if local_part.startswith(".") or local_part.endswith("."):
        return False

    if has_consecutive_dots(local_part):
        return False

    pattern = r"^[a-zA-Z0-9._%+-]+$"
    return bool(re.fullmatch(pattern, local_part))


def is_valid_domain_part(domain_part: str) -> bool:
    """Validate a single domain label.

    Args:
        domain_part: A single component of a domain.

    Returns:
        True if the domain label is valid, otherwise False.
    """
    if not 1 <= len(domain_part) <= 63:
        return False

    if domain_part.startswith("-") or domain_part.endswith("-"):
        return False

    pattern = r"^[a-zA-Z0-9-]+$"
    return bool(re.fullmatch(pattern, domain_part))


def is_valid_domain(domain: str) -> bool:
    """Validate the structure of a complete domain.

    Args:
        domain: The domain to validate.

    Returns:
        True if the domain has a valid basic structure.
    """
    if not domain or len(domain) > 253:
        return False

    if has_consecutive_dots(domain):
        return False

    domain_parts = domain.split(".")

    if len(domain_parts) < 2:
        return False

    if not all(is_valid_domain_part(part) for part in domain_parts):
        return False

    top_level_domain = domain_parts[-1]

    return bool(re.fullmatch(r"[a-zA-Z]{2,}", top_level_domain))


def is_valid_email(email: str) -> bool:
    """Validate the basic syntax of an email address.

    Args:
        email: The email address to validate.

    Returns:
        True if the email address has a valid basic structure.
    """
    if not isinstance(email, str):
        return False

    email = normalize_email(email)

    if not email or contains_whitespace(email):
        return False

    if len(email) > 254 or email.count("@") != 1:
        return False

    local_part, domain = email.split("@")

    return is_valid_local_part(local_part) and is_valid_domain(domain)
