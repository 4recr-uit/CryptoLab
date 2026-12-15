import json
import unittest

from app.utils.des_envelope import pack_ciphertext, unpack_ciphertext
from app.utils.encoding import decode_bytes, decode_hex, encode_bytes


class EncodingTests(unittest.TestCase):
    def test_hex_and_base64_known_answers(self):
        self.assertEqual(encode_bytes(b"hello", "Hex"), "68656C6C6F")
        self.assertEqual(encode_bytes(b"hello", "Base64"), "aGVsbG8=")
        self.assertEqual(decode_bytes("aGVsbG8=", "Base64"), b"hello")
        self.assertEqual(decode_hex(" 68 65\n6c6c6f "), b"hello")

    def test_invalid_representations(self):
        for text in ("", "0", "0x12", "GG", "１２", "-1", 123):
            with self.subTest(text=text), self.assertRaises(ValueError):
                decode_hex(text)
        for text in ("", "aGVsbG8", "aGVsbG8=!", "AB==", "🔐", 123):
            with self.subTest(text=text), self.assertRaises(ValueError):
                decode_bytes(text, "Base64")
        with self.assertRaises(ValueError):
            decode_hex("1234", length=8)
        with self.assertRaises(ValueError):
            decode_hex("00" * 20, max_bytes=8)
        for encoding in ("ASCII", None, []):
            with self.assertRaises(ValueError):
                decode_bytes("00", encoding)

    def test_envelope_round_trip_has_metadata_but_no_key(self):
        for encoding in ("Hex", "Base64"):
            packet = pack_ciphertext(bytes(range(16)), bytes(range(8)), encoding)
            payload = json.loads(packet)
            self.assertNotIn("key", payload)
            self.assertEqual((payload["algorithm"], payload["mode"], payload["padding"]), ("DES", "CBC", "PKCS7"))
            parsed = unpack_ciphertext(packet)
            self.assertEqual(parsed.ciphertext, bytes(range(16)))
            self.assertEqual(parsed.iv, bytes(range(8)))
            self.assertEqual(parsed.encoding, encoding)

    def test_envelope_rejects_malformed_metadata(self):
        valid = json.loads(pack_ciphertext(bytes(8), bytes(8)))
        for field, value in (("version", 2), ("version", True), ("algorithm", "AES"),
                             ("mode", "ECB"), ("padding", "None"), ("encoding", "ASCII"),
                             ("iv", "12"), ("iv", None), ("ciphertext", "00"), ("ciphertext", 5)):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                unpack_ciphertext(json.dumps({**valid, field: value}))
        for text in ("not JSON", "[]", "null", "{}", "[" * 2000 + "]" * 2000,
                     json.dumps({**valid, "key": "secret"}), " " * 24001,
                     '{"version": 1, "version": 1}'):
            with self.subTest(text=text[:30]), self.assertRaises(ValueError):
                unpack_ciphertext(text)

    def test_ciphertext_envelope_limits(self):
        for data in (b"", b"123", b"A" * 4112):
            with self.assertRaises(ValueError):
                pack_ciphertext(data, bytes(8))
        for encoding in ("Hex", "Base64"):
            packet = pack_ciphertext(bytes(4104), bytes(8), encoding)
            self.assertEqual(len(unpack_ciphertext(packet).ciphertext), 4104)
