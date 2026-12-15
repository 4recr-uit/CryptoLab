"""Strict bounded hexadecimal and Base64 representations."""

import base64
import binascii


def decode_hex(text: str, *, label: str = "Dữ liệu", length: int | None = None,
               max_bytes: int = 4104) -> bytes:
    if not isinstance(text, str):
        raise ValueError(f"{label} phải là chuỗi Hex.")
    if len(text) > max_bytes * 4 + 128:
        raise ValueError(f"{label} quá dài.")
    compact = "".join(text.split())
    if not compact or len(compact) % 2 or any(char not in "0123456789abcdefABCDEF" for char in compact):
        raise ValueError(f"{label} phải là Hex với số ký tự chẵn, chỉ dùng 0–9, A–F.")
    if len(compact) // 2 > max_bytes:
        raise ValueError(f"{label} vượt giới hạn {max_bytes} byte.")
    result = bytes.fromhex(compact)
    if length is not None and len(result) != length:
        raise ValueError(f"{label} phải có đúng {length} byte ({length * 2} ký tự Hex).")
    return result


def encode_bytes(data: bytes, encoding: str) -> str:
    if encoding == "Hex":
        return data.hex().upper()
    if encoding == "Base64":
        return base64.b64encode(data).decode("ascii")
    raise ValueError("Định dạng phải là Hex hoặc Base64.")


def decode_bytes(text: str, encoding: str, *, max_bytes: int = 4104) -> bytes:
    if encoding == "Hex":
        return decode_hex(text, max_bytes=max_bytes)
    if encoding != "Base64":
        raise ValueError("Định dạng phải là Hex hoặc Base64.")
    if not isinstance(text, str) or len(text) > max_bytes * 4 + 128:
        raise ValueError("Dữ liệu Base64 không hợp lệ hoặc quá dài.")
    try:
        compact = "".join(text.split()).encode("ascii")
        result = base64.b64decode(compact, validate=True)
    except (ValueError, binascii.Error) as error:
        raise ValueError("Dữ liệu Base64 không hợp lệ.") from error
    if not result or len(result) > max_bytes:
        raise ValueError(f"Dữ liệu phải có từ 1 đến {max_bytes} byte.")
    if base64.b64encode(result) != compact:
        raise ValueError("Dữ liệu Base64 phải có padding và biểu diễn chuẩn.")
    return result
