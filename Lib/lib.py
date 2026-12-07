def clean_string(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def clean_int(value: str | int | None) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def clean_float(value: str | int | float | None) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        value = str(value).strip().replace(',', '.')
        return float(value) if value else None
    except (ValueError, TypeError):
        return None

def validate_car(car: dict) -> list[str]:
    errors = []
    if car['id'] is None:
        errors.append('Invalid ID')
    if not car['manufacturer']:
        errors.append('Missing manufacturer')
    if not car['model']:
        errors.append('Missing model')
    return errors
