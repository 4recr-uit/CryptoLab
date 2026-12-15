"""Strict decimal parsing shared by numerical inputs."""


def parse_decimal(text: str, *, label: str = "Giá trị", max_digits: int = 13) -> int:
    """Accept surrounding whitespace, but no signs, fractions or Unicode digits."""
    value = text.strip()
    if not value:
        raise ValueError(f"{label} không được để trống.")
    if len(value) > max_digits:
        raise ValueError(f"{label} chỉ được có tối đa {max_digits} chữ số.")
    if any(char not in "0123456789" for char in value):
        raise ValueError(f"{label} phải là số nguyên không âm, chỉ dùng chữ số 0–9.")
    return int(value)
