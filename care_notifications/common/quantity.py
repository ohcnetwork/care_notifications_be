from decimal import Decimal


def format_quantity(value) -> str:
    """``Decimal("4.000000")`` -> ``"4"``, ``2.50`` -> ``"2.5"``."""
    return format(Decimal(value or 0).normalize(), "f")
