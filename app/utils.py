def get_field(row_or_model, name):
    """Get a field from either a sqlite3.Row/dict or an ORM model."""
    if row_or_model is None:
        return None
    # ORM model
    if hasattr(row_or_model, name):
        return getattr(row_or_model, name)
    # sqlite3.Row or dict-like
    return row_or_model[name]