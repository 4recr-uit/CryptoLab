import json
import unittest

from app.utils.aes_envelope import pack_ciphertext, unpack_ciphertext
from app.utils.des_envelope import pack_ciphertext as pack_des, unpack_ciphertext as unpack_des


class AESEnvelopeTests(unittest.TestCase):
    def test_round_trip_formats_and_maximum_payload(self):
        for encoding in ("Hex", "Base64"):
            for size in (16, 4112):
                packet = pack_ciphertext(bytes(size), bytes(range(16)), encoding)
                payload = json.loads(packet)
                self.assertEqual(payload["algorithm"], "AES-128")
                self.assertNotIn("key", payload)
                result = unpack_ciphertext(packet)
                self.assertEqual(result.ciphertext, bytes(size))
                self.assertEqual(result.iv, bytes(range(16)))
                self.assertEqual(result.encoding, encoding)

    def test_reject_cross_algorithm_packets(self):
        with self.assertRaisesRegex(ValueError, "AES-128"):
            unpack_ciphertext(pack_des(bytes(16), bytes(8)))
        with self.assertRaisesRegex(ValueError, "DES"):
            unpack_des(pack_ciphertext(bytes(16), bytes(16)))

    def test_invalid_metadata_and_data(self):
        valid = json.loads(pack_ciphertext(bytes(16), bytes(16)))
        for field, value in (("version", True), ("version", 2), ("algorithm", "AES-256"),
                             ("mode", "ECB"), ("padding", "None"), ("encoding", "ASCII"),
                             ("iv", "00" * 8), ("iv", None), ("ciphertext", "00" * 8),
                             ("ciphertext", "GG" * 16), ("ciphertext", 123)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                unpack_ciphertext(json.dumps({**valid, field: value}))
        for text in ("not JSON", "[]", "null", "{}", '{"version":1,"version":1}',
                     "[" * 2000 + "]" * 2000, " " * 24001, json.dumps({**valid, "key": "secret"})):
            with self.assertRaises(ValueError):
                unpack_ciphertext(text)

    def test_invalid_pack_lengths(self):
        for data in (b"", bytes(8), bytes(17), bytes(4128)):
            with self.assertRaises(ValueError):
                pack_ciphertext(data, bytes(16))
        with self.assertRaises(ValueError):
            pack_ciphertext(bytes(16), bytes(8))
