"""FIPS 197 and NIST CBC known answers, traces, inverses and input limits."""

import json
from pathlib import Path
import random
import unittest
from unittest.mock import patch

from app.algorithms.aes import (
    AESError, add_round_key, decrypt_block, decrypt_cbc, encrypt_block, encrypt_cbc,
    expand_key, generate_key, mix_columns, pad_pkcs7, shift_rows, state_matrix,
    sub_bytes, transform_block, transform_cbc, unpad_pkcs7,
)


class AESTests(unittest.TestCase):
    def setUp(self):
        self.key = bytes.fromhex("000102030405060708090A0B0C0D0E0F")
        self.block = bytes.fromhex("00112233445566778899AABBCCDDEEFF")
        self.iv = bytes(range(16))

    def test_known_block_answers(self):
        vectors = (
            (self.key.hex(), self.block.hex(), "69C4E0D86A7B0430D8CDB78070B4C55A"),
            ("00" * 16, "00" * 16, "66E94BD4EF8A2C3B884CFA59CA342B2E"),
            ("2B7E151628AED2A6ABF7158809CF4F3C", "3243F6A8885A308D313198A2E0370734",
             "3925841D02DC09FBDC118597196A0B32"),
            ("2B7E151628AED2A6ABF7158809CF4F3C", "6BC1BEE22E409F96E93D7E117393172A",
             "3AD77BB40D7A3660A89ECAF32466EF97"),
        )
        for key, plain, cipher in vectors:
            with self.subTest(cipher=cipher):
                k, p, c = map(bytes.fromhex, (key, plain, cipher))
                self.assertEqual(encrypt_block(p, k).output, c)
                self.assertEqual(decrypt_block(c, k).output, p)

    def test_fips197_intermediate_states(self):
        result = encrypt_block(self.block, self.key)
        expected = (
            "00102030405060708090A0B0C0D0E0F0",  # AddRoundKey 0
            "63CAB7040953D051CD60E0E7BA70E18C",  # SubBytes 1
            "6353E08C0960E104CD70B751BACAD0E7",  # ShiftRows 1
            "5F72641557F5BC92F7BE3B291DB9F91A",  # MixColumns 1
            "89D810E8855ACE682D1843D8CB128FE4",  # AddRoundKey 1
        )
        for step, value in zip(result.steps, expected):
            self.assertEqual(step.after.hex().upper(), value)

    def test_key_expansion_known_answers(self):
        schedule = expand_key(self.key)
        self.assertEqual(len(schedule.words), 44)
        self.assertEqual(len(schedule.round_keys), 11)
        self.assertEqual(schedule.round_keys[1].hex(), "d6aa74fdd2af72fadaa678f1d6ab76fe")
        self.assertEqual(schedule.round_keys[10].hex(), "13111d7fe3944a17f307a78b4d2b30c5")
        self.assertEqual(schedule.steps[0].rotated.hex(), "0d0e0f0c")
        self.assertEqual(schedule.steps[0].substituted.hex(), "d7ab76fe")
        self.assertEqual(schedule.steps[0].rcon.hex(), "01000000")
        self.assertEqual(schedule.steps[0].output.hex(), "d6aa74fd")

    def test_column_major_matrix_mapping(self):
        self.assertEqual(state_matrix(self.block), (
            ("00", "44", "88", "CC"), ("11", "55", "99", "DD"),
            ("22", "66", "AA", "EE"), ("33", "77", "BB", "FF"),
        ))

    def test_shift_rows_known_permutation(self):
        self.assertEqual(shift_rows(bytes(range(16))),
                         bytes([0, 5, 10, 15, 4, 9, 14, 3, 8, 13, 2, 7, 12, 1, 6, 11]))

    def test_mix_columns_known_column(self):
        source = bytes.fromhex("D4BF5D30") + bytes(12)
        self.assertEqual(mix_columns(source), bytes.fromhex("046681E5") + bytes(12))

    def test_transform_inverses(self):
        rng = random.Random(101)
        for _ in range(40):
            state = rng.randbytes(16)
            for operation in (sub_bytes, shift_rows, mix_columns):
                self.assertEqual(operation(operation(state), inverse=True), state)
            self.assertEqual(add_round_key(add_round_key(state, self.key), self.key), state)

    def test_trace_continuity_and_final_round(self):
        cipher = encrypt_block(self.block, self.key).output
        for result in (encrypt_block(self.block, self.key), decrypt_block(cipher, self.key)):
            self.assertEqual(len(result.steps), 40)
            self.assertEqual(result.steps[0].before, result.source)
            self.assertEqual(result.steps[-1].after, result.output)
            for before, after in zip(result.steps, result.steps[1:]):
                self.assertEqual(before.after, after.before)
            self.assertEqual(len([s for s in result.steps if "MixColumns" in s.operation]), 9)
            self.assertTrue(all("MixColumns" not in s.operation for s in result.steps if s.round_number == 10))
        inverse = decrypt_block(cipher, self.key)
        self.assertEqual([s.key_index for s in inverse.steps if s.operation == "AddRoundKey"], list(range(10, -1, -1)))
        self.assertEqual(inverse.steps[0].after.hex(), "7ad5fda789ef4e272bca100b3d9ff59f")

    def test_example_and_nist_cbc_vector(self):
        examples = json.loads((Path(__file__).resolve().parents[1] / "examples/aes.json").read_text(encoding="utf-8"))
        block = examples["block"]
        self.assertEqual(encrypt_block(bytes.fromhex(block["plaintext"]), bytes.fromhex(block["key"])).output.hex().upper(),
                         block["ciphertext"])
        cbc = examples["cbc_nist"]
        plain, key, iv, expected = (bytes.fromhex(cbc[field]) for field in ("plaintext", "key", "iv", "ciphertext"))
        result = encrypt_cbc(plain, key, iv, padding=False)
        self.assertEqual(result.output, expected)
        self.assertEqual(decrypt_cbc(expected, key, iv, padding=False).output, plain)
        self.assertEqual(result.blocks[0].aes.source.hex(), "6bc0bce12a459991e134741a7f9e1925")
        self.assertEqual(result.blocks[1].previous, expected[:16])
        padded = encrypt_cbc(plain, key, iv)
        self.assertEqual(padded.output[:64], expected)
        self.assertEqual(padded.padding_size, 16)

    def test_padding_all_lengths_and_invalid_padding(self):
        for length in range(49):
            plain = bytes(range(length))
            padded = pad_pkcs7(plain)
            self.assertEqual(padded[-1], 16 - length % 16)
            self.assertEqual(unpad_pkcs7(padded), plain)
        for data in (b"", b"a", b"a" * 15 + b"\x00", b"a" * 15 + b"\x11", b"a" * 14 + b"\x03\x02"):
            with self.assertRaises(AESError):
                unpad_pkcs7(data)

    def test_unicode_empty_and_binary_round_trips(self):
        rng = random.Random(101)
        messages = [b"", "  Xin chào! 🔐\nDòng thứ hai\t ".encode("utf-8")]
        messages.extend(rng.randbytes(size) for size in (1, 15, 16, 17, 31, 64, 129))
        for plain in messages:
            result = encrypt_cbc(plain, self.key, self.iv)
            self.assertEqual(decrypt_cbc(result.output, self.key, self.iv).output, plain)

    def test_invalid_key_block_iv_mode_and_padding_option(self):
        for length in (0, 8, 15, 17, 24, 32):
            with self.assertRaises(AESError):
                encrypt_block(self.block, bytes(length))
            with self.assertRaises(AESError):
                encrypt_block(bytes(length), self.key)
            with self.assertRaises(AESError):
                encrypt_cbc(b"hello", self.key, bytes(length))
        for bad in ("a" * 16, None, 16):
            with self.assertRaises(AESError):
                encrypt_block(bad, self.key)
        with self.assertRaises(AESError):
            transform_block(self.block, self.key, "bad")
        with self.assertRaises(AESError):
            transform_cbc(b"hello", self.key, self.iv, "bad")
        with self.assertRaises(AESError):
            encrypt_cbc(b"hello", self.key, self.iv, padding="yes")
        for data in (b"", b"a" * 15, b"a" * 17):
            with self.assertRaises(AESError):
                decrypt_cbc(data, self.key, self.iv)
            with self.assertRaises(AESError):
                encrypt_cbc(data, self.key, self.iv, padding=False)

    def test_maximum_size_and_byte_limits(self):
        data = b"A" * 4096
        cipher = encrypt_cbc(data, self.key, self.iv)
        self.assertEqual(len(cipher.output), 4112)
        self.assertEqual(len(cipher.blocks), 257)
        self.assertEqual(decrypt_cbc(cipher.output, self.key, self.iv).output, data)
        with self.assertRaisesRegex(AESError, "4096"):
            encrypt_cbc(data + b"A", self.key, self.iv)
        with self.assertRaisesRegex(AESError, "4112"):
            decrypt_cbc(bytes(4128), self.key, self.iv)

    def test_generated_key_length(self):
        with patch("app.algorithms.aes.token_bytes", return_value=self.key) as random:
            self.assertEqual(generate_key(), self.key)
            random.assert_called_once_with(16)

    def test_different_ivs_and_padding_corruption(self):
        first = encrypt_cbc(b"hello", self.key, self.iv)
        second = encrypt_cbc(b"hello", self.key, bytes(16))
        self.assertNotEqual(first.output, second.output)
        bad_iv = self.iv[:-1] + bytes([self.iv[-1] ^ 0xFF])
        with self.assertRaisesRegex(AESError, "Padding"):
            decrypt_cbc(first.output, self.key, bad_iv)
