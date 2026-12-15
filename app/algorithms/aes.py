"""Educational AES-128 with byte-level traces and CBC/PKCS#7.

State bytes are column-major: state[row, column] = data[4*column + row].
Reference: FIPS 197, https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.197.pdf
This implementation is for demonstrations, not constant-time production use.
"""

from dataclasses import dataclass
from secrets import token_bytes
from typing import Literal


BLOCK_SIZE = 16
MAX_PLAINTEXT_BYTES = 4096
MAX_CIPHERTEXT_BYTES = MAX_PLAINTEXT_BYTES + BLOCK_SIZE
Mode = Literal["encrypt", "decrypt"]
SBOX = bytes.fromhex(
    "637c777bf26b6fc53001672bfed7ab76 ca82c97dfa5947f0add4a2af9ca472c0 "
    "b7fd9326363ff7cc34a5e5f171d83115 04c723c31896059a071280e2eb27b275 "
    "09832c1a1b6e5aa0523bd6b329e32f84 53d100ed20fcb15b6acbbe394a4c58cf "
    "d0efaafb434d338545f9027f503c9fa8 51a3408f929d38f5bcb6da2110fff3d2 "
    "cd0c13ec5f974417c4a77e3d645d1973 60814fdc222a908846eeb814de5e0bdb "
    "e0323a0a4906245cc2d3ac629195e479 e7c8376d8dd54ea96c56f4ea657aae08 "
    "ba78252e1ca6b4c6e8dd741f4bbd8b8a 703eb5664803f60e613557b986c11d9e "
    "e1f8981169d98e949b1e87e9ce5528df 8ca1890dbfe6426841992d0fb054bb16"
)
INV_SBOX = bytes(SBOX.index(value) for value in range(256))
RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36)


class AESError(ValueError):
    """Invalid AES-128 input, key, IV or padding."""


@dataclass(frozen=True)
class WordStep:
    index: int
    previous: bytes
    rotated: bytes | None
    substituted: bytes | None
    rcon: bytes | None
    temp: bytes
    ancestor: bytes
    output: bytes


@dataclass(frozen=True)
class KeySchedule:
    key: bytes
    words: tuple[bytes, ...]
    round_keys: tuple[bytes, ...]
    steps: tuple[WordStep, ...]


@dataclass(frozen=True)
class StateStep:
    round_number: int
    operation: str
    before: bytes
    after: bytes
    key_index: int | None = None
    round_key: bytes | None = None


@dataclass(frozen=True)
class BlockResult:
    mode: Mode
    source: bytes
    output: bytes
    schedule: KeySchedule
    steps: tuple[StateStep, ...]


@dataclass(frozen=True)
class CBCBlock:
    index: int
    source: bytes
    previous: bytes
    aes: BlockResult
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
        raise AESError(f"{label} phải là bytes.")
    if length is not None and len(value) != length:
        raise AESError(f"{label} phải có đúng {length} byte.")


def _xor(first: bytes, second: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(first, second))


def _multiply(a: int, b: int) -> int:
    result = 0
    for _ in range(8):
        if b & 1:
            result ^= a
        a = ((a << 1) ^ (0x11B if a & 0x80 else 0)) & 0xFF
        b >>= 1
    return result


_PRODUCTS = {factor: tuple(_multiply(value, factor) for value in range(256))
             for factor in (1, 2, 3, 9, 11, 13, 14)}


def state_matrix(data: bytes) -> tuple[tuple[str, ...], ...]:
    """Hex matrix for display; input/output serialization remains column-major."""
    _bytes(data, "Trạng thái", length=BLOCK_SIZE)
    return tuple(tuple(f"{data[4 * col + row]:02X}" for col in range(4)) for row in range(4))


def sub_bytes(state: bytes, *, inverse: bool = False) -> bytes:
    _bytes(state, "Trạng thái", length=BLOCK_SIZE)
    table = INV_SBOX if inverse else SBOX
    return bytes(table[value] for value in state)


def shift_rows(state: bytes, *, inverse: bool = False) -> bytes:
    _bytes(state, "Trạng thái", length=BLOCK_SIZE)
    direction = -1 if inverse else 1
    return bytes(state[4 * ((col + direction * row) % 4) + row]
                 for col in range(4) for row in range(4))


def mix_columns(state: bytes, *, inverse: bool = False) -> bytes:
    _bytes(state, "Trạng thái", length=BLOCK_SIZE)
    coefficients = (14, 11, 13, 9) if inverse else (2, 3, 1, 1)
    result = bytearray(BLOCK_SIZE)
    for col in range(4):
        for row in range(4):
            for index in range(4):
                result[4 * col + row] ^= _PRODUCTS[coefficients[(index - row) % 4]][state[4 * col + index]]
    return bytes(result)


def add_round_key(state: bytes, round_key: bytes) -> bytes:
    _bytes(state, "Trạng thái", length=BLOCK_SIZE)
    _bytes(round_key, "Khóa vòng", length=BLOCK_SIZE)
    return _xor(state, round_key)


def expand_key(key: bytes) -> KeySchedule:
    _bytes(key, "Khóa AES-128", length=BLOCK_SIZE)
    words = [key[index:index + 4] for index in range(0, BLOCK_SIZE, 4)]
    steps = []
    for index in range(4, 44):
        previous = words[index - 1]
        temp = previous
        rotated = substituted = rcon = None
        if index % 4 == 0:
            rotated = previous[1:] + previous[:1]
            substituted = bytes(SBOX[value] for value in rotated)
            rcon = bytes([RCON[index // 4 - 1], 0, 0, 0])
            temp = _xor(substituted, rcon)
        output = _xor(words[index - 4], temp)
        steps.append(WordStep(index, previous, rotated, substituted, rcon, temp, words[index - 4], output))
        words.append(output)
    keys = tuple(b"".join(words[index:index + 4]) for index in range(0, 44, 4))
    return KeySchedule(key, tuple(words), keys, tuple(steps))


def generate_key() -> bytes:
    return token_bytes(BLOCK_SIZE)


def _crypt_block(block: bytes, schedule: KeySchedule, mode: Mode) -> BlockResult:
    state = block
    steps = []

    def record(operation, round_number, after, key_index=None):
        nonlocal state
        key = schedule.round_keys[key_index] if key_index is not None else None
        steps.append(StateStep(round_number, operation, state, after, key_index, key))
        state = after

    if mode == "encrypt":
        record("AddRoundKey", 0, add_round_key(state, schedule.round_keys[0]), 0)
        for round_number in range(1, 11):
            record("SubBytes", round_number, sub_bytes(state))
            record("ShiftRows", round_number, shift_rows(state))
            if round_number != 10:
                record("MixColumns", round_number, mix_columns(state))
            record("AddRoundKey", round_number, add_round_key(state, schedule.round_keys[round_number]), round_number)
    else:
        record("AddRoundKey", 0, add_round_key(state, schedule.round_keys[10]), 10)
        for round_number in range(1, 11):
            key_index = 10 - round_number
            record("InvShiftRows", round_number, shift_rows(state, inverse=True))
            record("InvSubBytes", round_number, sub_bytes(state, inverse=True))
            record("AddRoundKey", round_number, add_round_key(state, schedule.round_keys[key_index]), key_index)
            if round_number != 10:
                record("InvMixColumns", round_number, mix_columns(state, inverse=True))
    return BlockResult(mode, block, state, schedule, tuple(steps))


def transform_block(block: bytes, key: bytes, mode: Mode = "encrypt") -> BlockResult:
    _bytes(block, "Khối dữ liệu", length=BLOCK_SIZE)
    if mode not in ("encrypt", "decrypt"):
        raise AESError("Thao tác phải là mã hóa hoặc giải mã.")
    return _crypt_block(block, expand_key(key), mode)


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
        raise AESError("Dữ liệu đệm phải có độ dài dương, chia hết cho 16 byte.")
    count = data[-1]
    if not 1 <= count <= BLOCK_SIZE or data[-count:] != bytes([count]) * count:
        raise AESError("Padding PKCS#7 không hợp lệ; kiểm tra khóa, IV và bản mã.")
    return data[:-count]


def transform_cbc(data: bytes, key: bytes, iv: bytes, mode: Mode = "encrypt", *,
                  padding: bool = True) -> CBCResult:
    _bytes(data, "Dữ liệu")
    _bytes(iv, "IV", length=BLOCK_SIZE)
    if mode not in ("encrypt", "decrypt"):
        raise AESError("Thao tác phải là mã hóa hoặc giải mã.")
    if type(padding) is not bool:
        raise AESError("Tùy chọn padding phải là True hoặc False.")
    limit = MAX_PLAINTEXT_BYTES if mode == "encrypt" else MAX_CIPHERTEXT_BYTES
    if len(data) > limit:
        raise AESError(f"Dữ liệu vượt giới hạn {limit} byte cho chế độ học tập.")
    schedule = expand_key(key)
    working = pad_pkcs7(data) if mode == "encrypt" and padding else data
    if not working or len(working) % BLOCK_SIZE:
        raise AESError("Dữ liệu CBC phải có độ dài dương và chia hết cho 16 byte.")
    previous = iv
    blocks = []
    for offset in range(0, len(working), BLOCK_SIZE):
        source = working[offset:offset + BLOCK_SIZE]
        aes_input = _xor(source, previous) if mode == "encrypt" else source
        result = _crypt_block(aes_input, schedule, mode)
        output = result.output if mode == "encrypt" else _xor(result.output, previous)
        blocks.append(CBCBlock(offset // BLOCK_SIZE + 1, source, previous, result, output))
        previous = output if mode == "encrypt" else source
    combined = b"".join(block.output for block in blocks)
    output = unpad_pkcs7(combined) if mode == "decrypt" and padding else combined
    if mode == "decrypt" and padding and len(output) > MAX_PLAINTEXT_BYTES:
        raise AESError(f"Bản rõ vượt giới hạn {MAX_PLAINTEXT_BYTES} byte.")
    padded = working if mode == "encrypt" else combined
    padding_size = len(working) - len(data) if mode == "encrypt" else len(combined) - len(output)
    return CBCResult(mode, data, output, iv, padded, padding_size, tuple(blocks))


def encrypt_cbc(data: bytes, key: bytes, iv: bytes, *, padding: bool = True) -> CBCResult:
    return transform_cbc(data, key, iv, "encrypt", padding=padding)


def decrypt_cbc(data: bytes, key: bytes, iv: bytes, *, padding: bool = True) -> CBCResult:
    return transform_cbc(data, key, iv, "decrypt", padding=padding)
