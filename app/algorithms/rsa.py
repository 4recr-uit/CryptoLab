"""Textbook integer RSA for teaching, with traces of the actual calculations.

Small bounded primes keep deterministic trial division and GUI operations short.
This module does not implement padding, text encoding or production RSA keys.
"""

from dataclasses import dataclass
from math import gcd, isqrt
from secrets import choice, randbelow
from typing import Literal


MAX_PRIME = 1_000_000
MAX_MODULUS = MAX_PRIME ** 2
Mode = Literal["encrypt", "decrypt"]


class RSAError(ValueError):
    """A user-facing error with an optional field identifier."""

    def __init__(self, message: str, field: str = "value"):
        super().__init__(message)
        self.field = field


@dataclass(frozen=True)
class CalculationStep:
    title: str
    detail: str


@dataclass(frozen=True)
class RSAKey:
    p: int
    q: int
    e: int
    n: int
    phi: int
    d: int


@dataclass(frozen=True)
class KeyGenerationResult:
    key: RSAKey
    steps: tuple[CalculationStep, ...]


@dataclass(frozen=True)
class RSAResult:
    mode: Mode
    value: int
    output: int
    exponent: int
    modulus: int
    steps: tuple[CalculationStep, ...]


def _require_integer(value: int, field: str) -> None:
    if type(value) is not int:
        raise RSAError(f"{field} phải là số nguyên.", field)


def is_prime(value: int) -> bool:
    """Exact primality check within the supported classroom range."""
    _require_integer(value, "Số cần kiểm tra")
    if value > MAX_PRIME:
        raise RSAError(f"Số cần kiểm tra không được vượt quá {MAX_PRIME:,}.")
    if value < 2:
        return False
    if value == 2:
        return True
    if value % 2 == 0:
        return False
    return all(value % divisor for divisor in range(3, isqrt(value) + 1, 2))


def _validate_parameters(p: int, q: int, e: int) -> tuple[int, int]:
    for field, value in (("p", p), ("q", q)):
        _require_integer(value, field)
        if not 2 <= value <= MAX_PRIME:
            raise RSAError(f"{field} phải nằm trong khoảng 2 đến 1.000.000.", field)
        if not is_prime(value):
            raise RSAError(f"{field} = {value} không phải số nguyên tố.", field)
    if p == q:
        raise RSAError("p và q phải là hai số nguyên tố khác nhau.", "q")
    phi = (p - 1) * (q - 1)
    _require_integer(e, "e")
    if not 1 < e < phi:
        raise RSAError(f"e phải thỏa mãn 1 < e < φ(n) = {phi}.", "e")
    if gcd(e, phi) != 1:
        raise RSAError(f"e phải nguyên tố cùng nhau với φ(n): gcd({e}, {phi}) ≠ 1.", "e")
    return p * q, phi


def _inverse_with_trace(e: int, phi: int) -> tuple[int, tuple[CalculationStep, ...]]:
    # r = s*phi + t*e; keep both coefficients to explain Bezout's identity.
    old_r, r = phi, e
    old_s, s = 1, 0
    old_t, t = 0, 1
    steps = []
    while r:
        quotient, remainder = divmod(old_r, r)
        next_s = old_s - quotient * s
        next_t = old_t - quotient * t
        steps.append(CalculationStep(
            f"Euclid mở rộng · lần {len(steps) + 1}",
            f"{old_r} = {quotient} × {r} + {remainder}\n"
            f"Hệ số của số dư mới: s = {old_s} − {quotient} × ({s}) = {next_s}; "
            f"t = {old_t} − {quotient} × ({t}) = {next_t}.\n"
            f"{remainder} = ({next_s}) × {phi} + ({next_t}) × {e}.",
        ))
        old_r, r = r, remainder
        old_s, s = s, next_s
        old_t, t = t, next_t
    d = old_t % phi
    steps.append(CalculationStep(
        "Nghịch đảo modulo và khóa bí mật",
        f"1 = ({old_s}) × {phi} + ({old_t}) × {e}.\n"
        f"d = ({old_t}) mod {phi} = {d}.\n"
        f"Kiểm tra: e × d mod φ(n) = {e} × {d} mod {phi} = {(e * d) % phi}.",
    ))
    return d, tuple(steps)


def generate_key(p: int, q: int, e: int) -> KeyGenerationResult:
    n, phi = _validate_parameters(p, q, e)
    steps = [
        CalculationStep("Kiểm tra p và q",
                        f"p = {p}, q = {q}: hai số nguyên tố khác nhau.\n"
                        "Kiểm tra chính xác bằng phép chia thử đến căn bậc hai của từng số."),
        CalculationStep("Tính n và φ(n)",
                        f"n = p × q = {p} × {q} = {n}.\n"
                        f"φ(n) = (p − 1)(q − 1) = {p - 1} × {q - 1} = {phi}."),
        CalculationStep("Kiểm tra số mũ công khai e",
                        f"1 < {e} < {phi} và gcd({e}, {phi}) = 1.\n"
                        "e có nghịch đảo modulo φ(n); dùng Euclid mở rộng để tìm d."),
    ]
    d, inverse_steps = _inverse_with_trace(e, phi)
    steps.extend(inverse_steps)
    steps.append(CalculationStep("Cặp khóa đã tạo",
                                 f"Khóa công khai (e, n) = ({e}, {n}).\n"
                                 f"Khóa bí mật (d, n) = ({d}, {n})."))
    return KeyGenerationResult(RSAKey(p, q, e, n, phi, d), tuple(steps))


def modular_power(value: int, exponent: int, modulus: int) -> tuple[int, tuple[CalculationStep, ...]]:
    """Left-to-right square-and-multiply; each trace step is one exponent bit."""
    for field, number in (("value", value), ("exponent", exponent), ("modulus", modulus)):
        _require_integer(number, field)
    if not 2 <= modulus <= MAX_MODULUS:
        raise RSAError(f"Modulo phải nằm trong khoảng 2 đến {MAX_MODULUS}.")
    if not 0 <= value < modulus:
        raise RSAError(f"Dữ liệu phải thỏa mãn 0 ≤ giá trị < n = {modulus}.")
    if not 0 <= exponent <= MAX_MODULUS:
        raise RSAError(f"Số mũ phải nằm trong khoảng 0 đến {MAX_MODULUS}.")
    bits = bin(exponent)[2:]
    result = 1
    steps = [CalculationStep(
        "Chuẩn bị bình phương–nhân",
        f"Cần tính {value}^{exponent} mod {modulus}.\n"
        f"Số mũ {exponent} viết nhị phân: {bits}. Đọc các bit từ trái sang phải.\n"
        "Khởi tạo kết quả tích lũy R = 1. Mỗi bit: bình phương R; nếu bit là 1 thì nhân thêm cơ số.",
    )]
    for index, bit in enumerate(bits, 1):
        previous = result
        squared = previous * previous % modulus
        result = squared * value % modulus if bit == "1" else squared
        detail = f"Bình phương: {previous}² mod {modulus} = {squared}.\n"
        if bit == "1":
            detail += f"Bit = 1, nhân cơ số: {squared} × {value} mod {modulus} = {result}."
        else:
            detail += f"Bit = 0, không nhân cơ số: R = {result}."
        detail += f"\nSau {index} bit ({bits[:index]}), R = {result}."
        steps.append(CalculationStep(f"Bit {index}/{len(bits)} · {bit}", detail))
    return result, tuple(steps)


def transform(value: int, key: RSAKey, mode: Mode = "encrypt") -> RSAResult:
    if mode not in ("encrypt", "decrypt"):
        raise RSAError("Thao tác phải là mã hóa hoặc giải mã.")
    if not isinstance(key, RSAKey):
        raise RSAError("Cần tạo khóa RSA hợp lệ trước.", "key")
    n, phi = _validate_parameters(key.p, key.q, key.e)
    if (any(type(number) is not int for number in (key.n, key.phi, key.d))
            or key.n != n or key.phi != phi or not 1 <= key.d < phi or key.e * key.d % phi != 1):
        raise RSAError("Các thông số khóa RSA không nhất quán. Hãy tạo lại khóa.", "key")
    exponent = key.e if mode == "encrypt" else key.d
    output, steps = modular_power(value, exponent, key.n)
    formula = "c = m^e mod n" if mode == "encrypt" else "m = c^d mod n"
    steps += (CalculationStep("Kết quả mã hóa" if mode == "encrypt" else "Kết quả giải mã",
                              f"{formula}\n{value}^{exponent} mod {key.n} = {output}."),)
    return RSAResult(mode, value, output, exponent, key.n, steps)


def encrypt(value: int, key: RSAKey) -> RSAResult:
    return transform(value, key, "encrypt")


def decrypt(value: int, key: RSAKey) -> RSAResult:
    return transform(value, key, "decrypt")


def generate_example() -> tuple[KeyGenerationResult, int]:
    """Generate a small valid classroom example, not a production key pair."""
    primes = (31, 43, 53, 61, 71, 89, 101, 127, 149, 181, 211, 251)
    p = choice(primes)
    q = choice(tuple(prime for prime in primes if prime != p))
    phi = (p - 1) * (q - 1)
    e = next(candidate for candidate in (17, 257, 65537)
             if candidate < phi and gcd(candidate, phi) == 1)
    generated = generate_key(p, q, e)
    return generated, 2 + randbelow(generated.key.n - 2)
