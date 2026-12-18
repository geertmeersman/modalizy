"""Exceptions for Modalizy."""


class ModalizyException(Exception):
    """Base exception for Modalizy."""


class BadCredentialsException(ModalizyException):
    """Invalid credentials."""


class ModalizyServiceException(ModalizyException):
    """Service error."""
