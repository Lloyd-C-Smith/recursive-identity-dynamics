"""Input validation shared by the public identity interfaces."""


def _text(name: str, value: str, *, identifier: bool = False) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonempty string")
    if "\x00" in value:
        raise ValueError(f"{name} contains a null character")
    if identifier and (value != value.strip() or not value.isprintable()):
        raise ValueError(f"{name} must be printable without surrounding whitespace")
    return value


def _number(name: str, value: int, minimum: int, maximum: int = 2**63 - 1) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer between {minimum} and {maximum}")
    return value
