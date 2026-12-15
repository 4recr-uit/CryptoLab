"""Known answers, rule boundaries, validation and deterministic round trips."""

import itertools
import json
from pathlib import Path
import random
import unittest

from app.algorithms.playfair import (
    ALPHABET, PlayfairError, build_matrix, decrypt, encrypt, normalize, transform,
)


class PlayfairTests(unittest.TestCase):
    def test_classic_known_answer(self):
        result = encrypt("Hide the gold in the tree stump", "PLAYFAIR EXAMPLE")
        self.assertEqual(result.output, "BMODZBXDNABEKUDMUIXMMOUVIF")
        self.assertEqual(result.prepared, "HIDETHEGOLDINTHETREXESTUMP")
        self.assertEqual(result.normalized, "HIDETHEGOLDINTHETREESTUMP")
        self.assertEqual(decrypt(result.output, "PLAYFAIR EXAMPLE").output,
                         "HIDETHEGOLDINTHETREXESTUMP")

    def test_second_known_answer(self):
        self.assertEqual(encrypt("INSTRUMENTS", "MONARCHY").output, "GATLMZCLRQXA")

    def test_example_file_matches_known_answer(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "playfair.json"
        example = json.loads(path.read_text(encoding="utf-8"))
        result = encrypt(example["plaintext"], example["key"])
        self.assertEqual(result.output, example["ciphertext"])
        self.assertEqual(result.prepared, example["prepared"])

    def test_matrix_order_and_key_deduplication(self):
        self.assertEqual(build_matrix("PLAYFAIR EXAMPLE"), (
            tuple("PLAYF"), tuple("IREXM"), tuple("BCDGH"), tuple("KNOQS"), tuple("TUVWZ"),
        ))
        self.assertEqual(build_matrix("Jiggle"), build_matrix("IGLE"))

    def test_normalization(self):
        self.assertEqual(normalize(" jI g\n\t "), "IIG")

    def test_repeated_letters(self):
        result = encrypt("BALLOON", "MONARCHY")
        self.assertEqual(result.prepared, "BALXLOON")
        self.assertEqual([step.filler_added for step in result.steps], [False, True, False, False])

    def test_x_and_trailing_fillers(self):
        for plaintext, prepared in (("X", "XQ"), ("XX", "XQXQ"), ("XXX", "XQXQXQ"),
                                    ("A", "AX"), ("AX", "AX"), ("QQ", "QXQX")):
            with self.subTest(plaintext=plaintext):
                result = encrypt(plaintext, "KEY")
                self.assertEqual(result.prepared, prepared)
                self.assertEqual(decrypt(result.output, "KEY").output, prepared)

    def test_same_row_wraparound(self):
        self.assertEqual(encrypt("EA", "A").output, "AB")
        self.assertEqual(decrypt("AB", "A").output, "EA")

    def test_same_column_wraparound(self):
        self.assertEqual(encrypt("VA", "A").output, "AF")
        self.assertEqual(decrypt("AF", "A").output, "VA")

    def test_rectangle(self):
        self.assertEqual(encrypt("AG", "A").output, "BF")
        self.assertEqual(decrypt("BF", "A").output, "AG")

    def test_trace_agrees_with_matrix_and_result(self):
        result = encrypt("Hide the gold in the tree stump", "PLAYFAIR EXAMPLE")
        self.assertEqual("".join(step.source for step in result.steps), result.prepared)
        self.assertEqual("".join(step.result for step in result.steps), result.output)
        for number, step in enumerate(result.steps, 1):
            self.assertEqual(step.index, number)
            self.assertEqual("".join(result.matrix[r][c] for r, c in step.source_positions), step.source)
            self.assertEqual("".join(result.matrix[r][c] for r, c in step.result_positions), step.result)

    def test_invalid_plaintext_is_not_silently_removed(self):
        for text in ("", " \n", "Xin chào", "ABC123", "HELLO!", "ß", "ﬀ", "Ａ", "a🙂"):
            with self.subTest(text=text), self.assertRaises(PlayfairError):
                encrypt(text, "KEY")

    def test_invalid_key(self):
        for key in ("", "\t", "KHÓA", "KEY1", "ß"):
            with self.subTest(key=key), self.assertRaises(PlayfairError):
                encrypt("ABC", key)

    def test_invalid_ciphertext(self):
        for text in ("", "A", "ABC", "AJ", "AA", "ABCC", "A!", "A1"):
            with self.subTest(text=text), self.assertRaises(PlayfairError):
                decrypt(text, "KEY")

    def test_ciphertext_accepts_lowercase_and_spacing(self):
        self.assertEqual(decrypt("bm od\nzb xd na be ku dm ui xm mo uv if", "PLAYFAIR EXAMPLE").output,
                         "HIDETHEGOLDINTHETREXESTUMP")

    def test_invalid_mode(self):
        with self.assertRaises(PlayfairError):
            transform("AB", "KEY", "unknown")

    def test_all_distinct_pairs_round_trip(self):
        for first, second in itertools.permutations(ALPHABET, 2):
            pair = first + second
            result = encrypt(pair, "MONARCHY")
            self.assertEqual(decrypt(result.output, "MONARCHY").output, pair)

    def test_varied_messages_round_trip_to_prepared_text(self):
        rng = random.Random(101)
        for size in (1, 2, 3, 10, 31, 100, 1000):
            for _ in range(8):
                plaintext = "".join(rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(size))
                result = encrypt(plaintext, "NT GROUP ELEVEN")
                self.assertEqual(decrypt(result.output, "NT GROUP ELEVEN").output, result.prepared)


if __name__ == "__main__":
    unittest.main()
