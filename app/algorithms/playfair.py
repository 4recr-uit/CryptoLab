"""Playfair with an I/J square, X filler and Q as the filler for X.

Decryption deliberately preserves fillers: their removal is ambiguous.
Only ASCII letters and whitespace are accepted. Nothing is silently stripped.
"""

from dataclasses import dataclass
from typing import Literal


ALPHABET = "ABCDEFGHIKLMNOPQRSTUVWXYZ"
Mode = Literal["encrypt", "decrypt"]
Position = tuple[int, int]
Matrix = tuple[tuple[str, ...], ...]


class PlayfairError(ValueError):
    """An actionable input error, safe to present to the user."""


@dataclass(frozen=True)
class PairStep:
    index: int
    source: str
    result: str
    rule: str
    explanation: str
    source_positions: tuple[Position, Position]
    result_positions: tuple[Position, Position]
    filler_added: bool = False


@dataclass(frozen=True)
class PlayfairResult:
    mode: Mode
    normalized: str
    prepared: str
    output: str
    matrix: Matrix
    steps: tuple[PairStep, ...]


def normalize(text: str, *, label: str = "Văn bản", merge_j: bool = True) -> str:
    """Validate before uppercasing so Unicode expansions cannot slip through."""
    invalid = sorted({char for char in text if not char.isspace()
                      and char not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"})
    if invalid:
        shown = ", ".join(repr(char) for char in invalid[:5])
        raise PlayfairError(
            f"{label} chỉ nhận chữ Latin A–Z không dấu và khoảng trắng. "
            f"Ký tự không hợp lệ: {shown}."
        )
    normalized = "".join(char.upper() for char in text if not char.isspace())
    if not normalized:
        raise PlayfairError(f"{label} không được để trống.")
    if not merge_j and "J" in normalized:
        raise PlayfairError("Bản mã không được chứa J vì ma trận sử dụng I thay cho J.")
    return normalized.replace("J", "I") if merge_j else normalized


def build_matrix(key: str) -> Matrix:
    letters = "".join(dict.fromkeys(normalize(key, label="Khóa") + ALPHABET))
    return tuple(tuple(letters[start:start + 5]) for start in range(0, 25, 5))


def _prepare_pairs(text: str) -> list[tuple[str, bool]]:
    pairs = []
    index = 0
    while index < len(text):
        first = text[index]
        if index + 1 == len(text) or text[index + 1] == first:
            pairs.append((first + ("Q" if first == "X" else "X"), True))
            index += 1
        else:
            pairs.append((text[index:index + 2], False))
            index += 2
    return pairs


def transform(text: str, key: str, mode: Mode = "encrypt") -> PlayfairResult:
    if mode not in ("encrypt", "decrypt"):
        raise PlayfairError("Thao tác phải là mã hóa hoặc giải mã.")
    matrix = build_matrix(key)
    normalized = normalize(text, label="Văn bản" if mode == "encrypt" else "Bản mã",
                           merge_j=mode == "encrypt")
    if mode == "decrypt":
        if len(normalized) % 2:
            raise PlayfairError("Bản mã phải có số chữ cái chẵn để chia thành các cặp.")
        pairs = [(normalized[i:i + 2], False) for i in range(0, len(normalized), 2)]
        if any(pair[0] == pair[1] for pair, _ in pairs):
            raise PlayfairError("Bản mã không hợp lệ: hai chữ trong cùng một cặp phải khác nhau.")
    else:
        pairs = _prepare_pairs(normalized)

    positions = {char: (row, col) for row, line in enumerate(matrix)
                 for col, char in enumerate(line)}
    delta = 1 if mode == "encrypt" else -1
    steps = []
    for index, (pair, filler_added) in enumerate(pairs, start=1):
        first, second = positions[pair[0]], positions[pair[1]]
        r1, c1 = first
        r2, c2 = second
        if r1 == r2:
            targets = ((r1, (c1 + delta) % 5), (r2, (c2 + delta) % 5))
            rule = "Cùng hàng"
            direction = "phải" if delta == 1 else "trái"
            explanation = f"Dịch mỗi chữ sang {direction} một ô; quay vòng khi qua mép bảng."
        elif c1 == c2:
            targets = (((r1 + delta) % 5, c1), ((r2 + delta) % 5, c2))
            rule = "Cùng cột"
            direction = "xuống" if delta == 1 else "lên"
            explanation = f"Dịch mỗi chữ {direction} một ô; quay vòng khi qua mép bảng."
        else:
            targets = ((r1, c2), (r2, c1))
            rule = "Hình chữ nhật"
            explanation = "Giữ hàng của từng chữ và lấy cột của chữ còn lại."
        output = "".join(matrix[row][col] for row, col in targets)
        steps.append(PairStep(index, pair, output, rule, explanation,
                              (first, second), targets, filler_added))
    return PlayfairResult(mode, normalized, "".join(pair for pair, _ in pairs),
                          "".join(step.result for step in steps), matrix, tuple(steps))


def encrypt(text: str, key: str) -> PlayfairResult:
    return transform(text, key, "encrypt")


def decrypt(text: str, key: str) -> PlayfairResult:
    return transform(text, key, "decrypt")
