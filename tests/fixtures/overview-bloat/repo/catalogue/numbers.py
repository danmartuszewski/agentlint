def object_sort_key(number: str) -> tuple:
    """Sort key for numbers such as 1987.12.3 and 1987.12.3a."""
    key = []
    for part in number.split("."):
        digits = "".join(c for c in part if c.isdigit())
        key.append((int(digits or 0), part))
    return tuple(key)
