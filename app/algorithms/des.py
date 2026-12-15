"""Educational DES, raw blocks and CBC with PKCS#7; no GUI dependencies.

Parity bits are ignored by PC-1. All 8-byte keys are accepted for experiments;
generated keys have odd parity and avoid weak/semi-weak schedules.
"""

from dataclasses import dataclass
from secrets import token_bytes
from typing import Literal

from app.algorithms.des_tables import EXPANSION, FP, IP, P, PC1, PC2, SBOXES, SHIFTS


BLOCK_SIZE = 8
MAX_PLAINTEXT_BYTES = 4096
MAX_CIPHERTEXT_BYTES = MAX_PLAINTEXT_BYTES + BLOCK_SIZE
Mode = Literal["encrypt", "decrypt"]


class DESError(ValueError):
    """Invalid DES key, block, mode or padding."""


@dataclass(frozen=True)
class KeyRound:
    index: int
    shift: int
    c: int
    d: int
    subkey: int


@dataclass(frozen=True)
class KeySchedule:
    key: bytes
    pc1: int
    rounds: tuple[KeyRound, ...]


@dataclass(frozen=True)
class SBoxStep:
    index: int
    value: int
    row: int
    column: int
    output: int


@dataclass(frozen=True)
class RoundTrace:
    index: int
    key_index: int
    left_in: int
    right_in: int
    subkey: int
    expanded: int
    mixed: int
    substituted: int
    f_output: int
    left_out: int
    right_out: int
    sboxes: tuple[SBoxStep, ...]


@dataclass(frozen=True)
class BlockResult:
    mode: Mode
    source: bytes
    output: bytes
    initial: int
    preoutput: int
    schedule: KeySchedule
    rounds: tuple[RoundTrace, ...]


@dataclass(frozen=True)
class CBCBlock:
    index: int
    source: bytes
    previous: bytes
    des: BlockResult
    output: bytes


@dataclass(frozen=True)
class CBCResult:
    mode: Mode
    source: bytes
    output: bytes
    iv: bytes
    padded: bytes
    padding_size: int
    blocks: tuple[CBCBlock, ...]


def _bytes(value: bytes, label: str, *, length: int | None = None) -> None:
    if not isinstance(value, bytes):
        raise DESError(f"{label} phải là bytes.")
    if length is not None and len(value) != length:
        raise DESError(f"{label} phải có đúng {length} byte.")


def _permute(value: int, table: tuple[int, ...], width: int) -> int:
    result = 0
    for position in table:
        result = (result << 1) | ((value >> (width - position)) & 1)
    return result


def key_schedule(key: bytes) -> KeySchedule:
    _bytes(key, "Khóa DES", length=BLOCK_SIZE)
    pc1 = _permute(int.from_bytes(key, "big"), PC1, 64)
    c, d = pc1 >> 28, pc1 & 0xFFFFFFF
    rounds = []
    for index, shift in enumerate(SHIFTS, 1):
        c = ((c << shift) | (c >> (28 - shift))) & 0xFFFFFFF
        d = ((d << shift) | (d >> (28 - shift))) & 0xFFFFFFF
        rounds.append(KeyRound(index, shift, c, d, _permute((c << 28) | d, PC2, 56)))
    return KeySchedule(key, pc1, tuple(rounds))


def has_odd_parity(key: bytes) -> bool:
    _bytes(key, "Khóa DES", length=BLOCK_SIZE)
    return all(byte.bit_count() % 2 == 1 for byte in key)


def generate_key() -> bytes:
    while True:
        raw = token_bytes(BLOCK_SIZE)
        key = bytes((byte & 0xFE) | (1 ^ ((byte & 0xFE).bit_count() & 1)) for byte in raw)
        if len({step.subkey for step in key_schedule(key).rounds}) > 4:
            return key


def _crypt_block(block: bytes, schedule: KeySchedule, mode: Mode) -> BlockResult:
    initial = _permute(int.from_bytes(block, "big"), IP, 64)
    left, right = initial >> 32, initial & 0xFFFFFFFF
    keys = schedule.rounds if mode == "encrypt" else tuple(reversed(schedule.rounds))
    rounds = []
    for index, key_round in enumerate(keys, 1):
        expanded = _permute(right, EXPANSION, 32)
        mixed = expanded ^ key_round.subkey
        substituted = 0
        sboxes = []
        for box_index, box in enumerate(SBOXES):
            value = (mixed >> (42 - 6 * box_index)) & 0x3F
            row = ((value & 0x20) >> 4) | (value & 1)
            column = (value >> 1) & 0xF
            output = box[row][column]
            substituted = (substituted << 4) | output
            sboxes.append(SBoxStep(box_index + 1, value, row, column, output))
        f_output = _permute(substituted, P, 32)
        next_left, next_right = right, left ^ f_output
        rounds.append(RoundTrace(index, key_round.index, left, right, key_round.subkey,
                                 expanded, mixed, substituted, f_output,
                                 next_left, next_right, tuple(sboxes)))
        left, right = next_left, next_right
    preoutput = (right << 32) | left
    output = _permute(preoutput, FP, 64).to_bytes(BLOCK_SIZE, "big")
    return BlockResult(mode, block, output, initial, preoutput, schedule, tuple(rounds))


def transform_block(block: bytes, key: bytes, mode: Mode = "encrypt") -> BlockResult:
    _bytes(block, "Khối dữ liệu", length=BLOCK_SIZE)
    if mode not in ("encrypt", "decrypt"):
        raise DESError("Thao tác phải là mã hóa hoặc giải mã.")
    return _crypt_block(block, key_schedule(key), mode)


def encrypt_block(block: bytes, key: bytes) -> BlockResult:
    return transform_block(block, key, "encrypt")


def decrypt_block(block: bytes, key: bytes) -> BlockResult:
    return transform_block(block, key, "decrypt")


def pad_pkcs7(data: bytes) -> bytes:
    _bytes(data, "Dữ liệu")
    count = BLOCK_SIZE - len(data) % BLOCK_SIZE
    return data + bytes([count]) * count


def unpad_pkcs7(data: bytes) -> bytes:
    _bytes(data, "Dữ liệu")
    if not data or len(data) % BLOCK_SIZE:
        raise DESError("Dữ liệu đệm phải có độ dài dương, chia hết cho 8 byte.")
    count = data[-1]
    if not 1 <= count <= BLOCK_SIZE or data[-count:] != bytes([count]) * count:
        raise DESError("Padding PKCS#7 không hợp lệ; kiểm tra khóa, IV và bản mã.")
    return data[:-count]


def _xor(first: bytes, second: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(first, second))


def transform_cbc(data: bytes, key: bytes, iv: bytes, mode: Mode = "encrypt", *,
                  padding: bool = True) -> CBCResult:
    _bytes(data, "Dữ liệu")
    _bytes(iv, "IV", length=BLOCK_SIZE)
    if mode not in ("encrypt", "decrypt"):
        raise DESError("Thao tác phải là mã hóa hoặc giải mã.")
    if type(padding) is not bool:
        raise DESError("Tùy chọn padding phải là True hoặc False.")
    limit = MAX_PLAINTEXT_BYTES if mode == "encrypt" else MAX_CIPHERTEXT_BYTES
    if len(data) > limit:
        raise DESError(f"Dữ liệu vượt giới hạn {limit} byte cho chế độ học tập.")
    schedule = key_schedule(key)
    working = pad_pkcs7(data) if mode == "encrypt" and padding else data
    if not working or len(working) % BLOCK_SIZE:
        raise DESError("Dữ liệu CBC phải có độ dài dương và chia hết cho 8 byte.")
    previous = iv
    blocks = []
    for offset in range(0, len(working), BLOCK_SIZE):
        source = working[offset:offset + BLOCK_SIZE]
        des_input = _xor(source, previous) if mode == "encrypt" else source
        result = _crypt_block(des_input, schedule, mode)
        output = result.output if mode == "encrypt" else _xor(result.output, previous)
        blocks.append(CBCBlock(offset // BLOCK_SIZE + 1, source, previous, result, output))
        previous = output if mode == "encrypt" else source
    combined = b"".join(block.output for block in blocks)
    padded = working if mode == "encrypt" else combined
    output = unpad_pkcs7(combined) if mode == "decrypt" and padding else combined
    if mode == "decrypt" and padding and len(output) > MAX_PLAINTEXT_BYTES:
        raise DESError(f"Bản rõ vượt giới hạn {MAX_PLAINTEXT_BYTES} byte.")
    padding_size = (len(working) - len(data) if mode == "encrypt"
                    else len(combined) - len(output))
    return CBCResult(mode, data, output, iv, padded, padding_size, tuple(blocks))


def encrypt_cbc(data: bytes, key: bytes, iv: bytes, *, padding: bool = True) -> CBCResult:
    return transform_cbc(data, key, iv, "encrypt", padding=padding)


def decrypt_cbc(data: bytes, key: bytes, iv: bytes, *, padding: bool = True) -> CBCResult:
    return transform_cbc(data, key, iv, "decrypt", padding=padding)
