"""Exceptions shared by more than one service module."""


class ValidationError(Exception):
    """The caller supplied unusable input. str(exc) is a client-safe message."""