"""Known DES/CBC answers, intermediate states and invalid-input boundaries."""

import json
from pathlib import Path
import random
import unittest
from unittest.mock import patch

from app.algorithms.des import (
    DESError, MAX_PLAINTEXT_BYTES, decrypt_block, decrypt_cbc, encrypt_block,
    encrypt_cbc, generate_key, has_odd_parity, key_schedule, pad_pkcs7,
    transform_block, transform_cbc, unpad_pkcs7,
)


class DESTests(unittest.TestCase):
    def setUp(self):
        self.key = bytes.fromhex("133457799BBCDFF1")
        self.block = bytes.fromhex("0123456789ABCDEF")
        self.iv = bytes.fromhex("1234567890ABCDEF")

    def test_known_block_answers(self):
        vectors = (
            ("133457799BBCDFF1", "0123456789ABCDEF", "85E813540F0AB405"),
            ("0000000000000000", "0000000000000000", "8CA64DE9C1B123A7"),
            ("FFFFFFFFFFFFFFFF", "FFFFFFFFFFFFFFFF", "7359B2163E4EDC58"),
            # FIPS 81, table B1, first block.
            ("0123456789ABCDEF", "4E6F772069732074", "3FA40E8A984D4815"),
        )
        for key, plain, cipher in vectors:
            with self.subTest(key=key):
                k, p, c = map(bytes.fromhex, (key, plain, cipher))
                self.assertEqual(encrypt_block(p, k).output, c)
                self.assertEqual(decrypt_block(c, k).output, p)

    def test_known_key_schedule(self):
        schedule = key_schedule(self.key)
        self.assertEqual(schedule.pc1, 0xF0CCAAF556678F)
        self.assertEqual(schedule.rounds[0].subkey, 0x1B02EFFC7072)
        self.assertEqual(schedule.rounds[-1].subkey, 0xCB3D8B0E17F5)
        self.assertEqual((schedule.rounds[-1].c, schedule.rounds[-1].d), (0xF0CCAAF, 0x556678F))

    def test_known_first_round(self):
        result = encrypt_block(self.block, self.key)
        self.assertEqual(result.initial, 0xCC00CCFFF0AAF0AA)
        step = result.rounds[0]
        self.assertEqual(step.expanded, 0x7A15557A1555)
        self.assertEqual(step.mixed, 0x6117BA866527)
        self.assertEqual(step.substituted, 0x5C82B597)
        self.assertEqual(step.f_output, 0x234AA9BB)
        self.assertEqual((step.left_out, step.right_out), (0xF0AAF0AA, 0xEF4A6544))
        self.assertEqual((step.sboxes[0].value, step.sboxes[0].row,
                          step.sboxes[0].column, step.sboxes[0].output), (24, 0, 12, 5))

    def test_trace_connects_every_round(self):
        result = encrypt_block(self.block, self.key)
        self.assertEqual(len(result.rounds), 16)
        for index, step in enumerate(result.rounds):
            self.assertEqual(step.left_out, step.right_in)
            self.assertEqual(step.right_out, step.left_in ^ step.f_output)
            if index:
                previous = result.rounds[index - 1]
                self.assertEqual((step.left_in, step.right_in), (previous.left_out, previous.right_out))
        last = result.rounds[-1]
        self.assertEqual(result.preoutput, (last.right_out << 32) | last.left_out)
        decrypted = decrypt_block(result.output, self.key)
        self.assertEqual([step.key_index for step in decrypted.rounds], list(range(16, 0, -1)))

    def test_fips81_cbc_known_answer(self):
        data = b"Now is the time for all "
        key = bytes.fromhex("0123456789ABCDEF")
        cipher = bytes.fromhex("E5C7CDDE872BF27C43E934008C389C0F683788499A7C05F6")
        result = encrypt_cbc(data, key, self.iv, padding=False)
        self.assertEqual(result.output, cipher)
        self.assertEqual(result.blocks[0].des.source.hex(), "5c5b2158f9d8ed9b")
        self.assertEqual(result.blocks[1].previous, cipher[:8])
        self.assertEqual(decrypt_cbc(cipher, key, self.iv, padding=False).output, data)
        padded = encrypt_cbc(data, key, self.iv)
        self.assertEqual(padded.output[:24], cipher)
        self.assertEqual(padded.padding_size, 8)
        self.assertEqual(decrypt_cbc(padded.output, key, self.iv).output, data)

    def test_example_file(self):
        example = json.loads((Path(__file__).resolve().parents[1] / "examples/des.json").read_text(encoding="utf-8"))
        block = example["block"]
        self.assertEqual(encrypt_block(bytes.fromhex(block["plaintext"]), bytes.fromhex(block["key"])).output.hex().upper(),
                         block["ciphertext"])
        cbc = example["cbc_fips81"]
        self.assertEqual(encrypt_cbc(bytes.fromhex(cbc["plaintext"]), bytes.fromhex(cbc["key"]),
                                     bytes.fromhex(cbc["iv"]), padding=False).output.hex().upper(), cbc["ciphertext"])

    def test_padding_all_lengths(self):
        for length in range(25):
            data = bytes(range(length))
            padded = pad_pkcs7(data)
            self.assertEqual(len(padded) % 8, 0)
            self.assertEqual(padded[-1], 8 - length % 8)
            self.assertEqual(unpad_pkcs7(padded), data)

    def test_invalid_padding(self):
        for data in (b"", b"a", b"1234567\x00", b"1234567\x09", b"123456\x03\x02"):
            with self.subTest(data=data), self.assertRaises(DESError):
                unpad_pkcs7(data)

    def test_unicode_and_whitespace_preserved(self):
        text = "  Xin chào Việt Nam! 🔐\nDòng thứ hai\t "
        result = encrypt_cbc(text.encode("utf-8"), self.key, self.iv)
        self.assertEqual(decrypt_cbc(result.output, self.key, self.iv).output.decode("utf-8"), text)

    def test_empty_message(self):
        result = encrypt_cbc(b"", self.key, self.iv)
        self.assertEqual(len(result.output), 8)
        self.assertEqual(decrypt_cbc(result.output, self.key, self.iv).output, b"")

    def test_parity_bits_do_not_change_result(self):
        altered = bytes(byte ^ 1 for byte in self.key)
        self.assertTrue(has_odd_parity(self.key))
        self.assertFalse(has_odd_parity(altered))
        self.assertEqual(encrypt_block(self.block, self.key).output, encrypt_block(self.block, altered).output)

    def test_generated_keys_parity_and_weak_key_retry(self):
        with patch("app.algorithms.des.token_bytes", side_effect=[b"\0" * 8, self.key]):
            self.assertEqual(generate_key(), self.key)
        for _ in range(10):
            key = generate_key()
            self.assertTrue(has_odd_parity(key))
            self.assertGreater(len({step.subkey for step in key_schedule(key).rounds}), 4)

    def test_different_ivs_change_ciphertext(self):
        first = encrypt_cbc(b"hello", self.key, self.iv)
        second = encrypt_cbc(b"hello", self.key, bytes(8))
        self.assertNotEqual(first.output, second.output)

    def test_deterministic_padding_corruption_is_rejected(self):
        result = encrypt_cbc(b"hello", self.key, self.iv)
        invalid_iv = self.iv[:-1] + bytes([self.iv[-1] ^ 0xFF])
        with self.assertRaisesRegex(DESError, "Padding"):
            decrypt_cbc(result.output, self.key, invalid_iv)

    def test_invalid_lengths_types_and_modes(self):
        for data in (b"", b"1234567", b"123456789", "01234567", None):
            with self.subTest(data=data), self.assertRaises(DESError):
                encrypt_block(data, self.key)
        for key in (b"", b"1234567", "01234567"):
            with self.assertRaises(DESError):
                encrypt_block(self.block, key)
        for iv in (b"", b"1234567", "01234567"):
            with self.assertRaises(DESError):
                encrypt_cbc(b"hello", self.key, iv)
        for data in (b"", b"123", b"123456789"):
            with self.assertRaises(DESError):
                decrypt_cbc(data, self.key, self.iv)
            with self.assertRaises(DESError):
                encrypt_cbc(data, self.key, self.iv, padding=False)
        with self.assertRaises(DESError):
            transform_block(self.block, self.key, "bad")
        with self.assertRaises(DESError):
            transform_cbc(b"hello", self.key, self.iv, "bad")
        with self.assertRaises(DESError):
            encrypt_cbc(b"hello", self.key, self.iv, padding="yes")

    def test_maximum_length_and_limit(self):
        data = b"A" * MAX_PLAINTEXT_BYTES
        result = encrypt_cbc(data, self.key, self.iv)
        self.assertEqual(len(result.output), MAX_PLAINTEXT_BYTES + 8)
        self.assertEqual(decrypt_cbc(result.output, self.key, self.iv).output, data)
        with self.assertRaisesRegex(DESError, "4096"):
            encrypt_cbc(data + b"A", self.key, self.iv)
        with self.assertRaisesRegex(DESError, "4104"):
            decrypt_cbc(b"A" * 4112, self.key, self.iv)

    def test_varied_binary_messages(self):
        rng = random.Random(101)
        for length in (1, 7, 8, 9, 16, 31, 65):
            key = rng.randbytes(8)
            iv = rng.randbytes(8)
            data = rng.randbytes(length)
            encrypted = encrypt_cbc(data, key, iv)
            self.assertEqual(decrypt_cbc(encrypted.output, key, iv).output, data)


if __name__ == "__main__":
    unittest.main()
