"""AES-128 CBC classroom message format, with IV but never the secret key."""

from dataclasses import dataclass
import json

from app.algorithms.aes import BLOCK_SIZE, MAX_CIPHERTEXT_BYTES
from app.utils.encoding import decode_bytes, decode_hex, encode_bytes


MAX_ENVELOPE_LENGTH = 24_000


@dataclass(frozen=True)
class AESEnvelope:
    iv: bytes
    ciphertext: bytes
    encoding: str


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Gói bản mã có trường trùng: {key}.")
        result[key] = value
    return result


def pack_ciphertext(ciphertext: bytes, iv: bytes, encoding: str = "Hex") -> str:
    if not isinstance(iv, bytes) or len(iv) != BLOCK_SIZE:
        raise ValueError("IV phải có đúng 16 byte.")
    if (not isinstance(ciphertext, bytes) or not ciphertext or len(ciphertext) % BLOCK_SIZE
            or len(ciphertext) > MAX_CIPHERTEXT_BYTES):
        raise ValueError("Bản mã CBC phải chia hết cho 16 và không vượt 4112 byte.")
    return json.dumps({"version": 1, "algorithm": "AES-128", "mode": "CBC", "padding": "PKCS7",
                       "encoding": encoding, "iv": iv.hex().upper(),
                       "ciphertext": encode_bytes(ciphertext, encoding)}, indent=2)


def unpack_ciphertext(text: str) -> AESEnvelope:
    if not isinstance(text, str) or len(text) > MAX_ENVELOPE_LENGTH:
        raise ValueError("Gói bản mã quá dài; giới hạn 24.000 ký tự.")
    try:
        payload = json.loads(text, object_pairs_hook=_unique_fields)
    except (json.JSONDecodeError, RecursionError) as error:
        raise ValueError("Cần dán đầy đủ gói bản mã JSON được ứng dụng tạo ra.") from error
    fields = {"version", "algorithm", "mode", "padding", "encoding", "iv", "ciphertext"}
    if not isinstance(payload, dict) or set(payload) != fields:
        raise ValueError("Gói bản mã thiếu trường hoặc có trường không được hỗ trợ.")
    if type(payload["version"]) is not int or payload["version"] != 1:
        raise ValueError("Phiên bản gói bản mã không được hỗ trợ.")
    if (payload["algorithm"], payload["mode"], payload["padding"]) != ("AES-128", "CBC", "PKCS7"):
        raise ValueError("Gói bản mã phải dùng AES-128 / CBC / PKCS7.")
    iv = decode_hex(payload["iv"], label="IV trong gói", length=BLOCK_SIZE, max_bytes=BLOCK_SIZE)
    data = decode_bytes(payload["ciphertext"], payload["encoding"], max_bytes=MAX_CIPHERTEXT_BYTES)
    if len(data) % BLOCK_SIZE:
        raise ValueError("Bản mã CBC phải có độ dài chia hết cho 16 byte.")
    return AESEnvelope(iv, data, payload["encoding"])
