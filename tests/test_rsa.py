"""Known RSA answers, validation boundaries and independent arithmetic checks."""

from dataclasses import replace
import json
from math import gcd
from pathlib import Path
import random
import unittest

from app.algorithms.rsa import (
    MAX_PRIME, RSAError, decrypt, encrypt, generate_example, generate_key,
    is_prime, modular_power, transform,
)


class RSATests(unittest.TestCase):
    def setUp(self):
        self.key = generate_key(61, 53, 17).key

    def test_classic_key_and_known_ciphertext(self):
        self.assertEqual((self.key.n, self.key.phi, self.key.d), (3233, 3120, 2753))
        self.assertEqual(encrypt(65, self.key).output, 2790)
        self.assertEqual(decrypt(2790, self.key).output, 65)

    def test_second_known_answer(self):
        key = generate_key(17, 11, 7).key
        self.assertEqual((key.n, key.phi, key.d), (187, 160, 23))
        self.assertEqual(encrypt(88, key).output, 11)
        self.assertEqual(decrypt(11, key).output, 88)

    def test_example_file(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "rsa.json"
        example = json.loads(path.read_text(encoding="utf-8"))
        key = generate_key(example["p"], example["q"], example["e"]).key
        self.assertEqual((key.n, key.phi, key.d), (example["n"], example["phi"], example["d"]))
        self.assertEqual(encrypt(example["plaintext"], key).output, example["ciphertext"])

    def test_primality(self):
        for number in (2, 3, 5, 61, 97, 997, 999983):
            self.assertTrue(is_prime(number), number)
        for number in (-1, 0, 1, 4, 9, 49, 121, 561, 1105, MAX_PRIME):
            self.assertFalse(is_prime(number), number)
        with self.assertRaises(RSAError):
            is_prime(MAX_PRIME + 1)

    def test_invalid_prime_parameters(self):
        for p, q in ((1, 53), (-61, 53), (61, 1), (4, 53), (61, 49), (61, 61),
                     (MAX_PRIME + 1, 53), (61, MAX_PRIME + 1)):
            with self.subTest(p=p, q=q), self.assertRaises(RSAError):
                generate_key(p, q, 17)

    def test_invalid_exponent(self):
        for e in (-1, 0, 1, 3120, 3121, 12):
            with self.subTest(e=e), self.assertRaises(RSAError):
                generate_key(61, 53, e)

    def test_non_integer_parameters(self):
        for bad in (True, 61.0, "61", None):
            with self.subTest(bad=bad):
                for args in ((bad, 53, 17), (61, bad, 17), (61, 53, bad)):
                    with self.assertRaises(RSAError):
                        generate_key(*args)
                with self.assertRaises(RSAError):
                    encrypt(bad, self.key)

    def test_smallest_usable_key(self):
        key = generate_key(2, 5, 3).key
        for value in range(key.n):
            self.assertEqual(decrypt(encrypt(value, key).output, key).output, value)
        with self.assertRaises(RSAError):
            generate_key(2, 3, 1)

    def test_data_bounds_and_non_coprime_messages(self):
        for value in (0, 1, self.key.p, self.key.q, self.key.n - 1):
            with self.subTest(value=value):
                encrypted = encrypt(value, self.key)
                self.assertEqual(encrypted.output, pow(value, self.key.e, self.key.n))
                self.assertEqual(decrypt(encrypted.output, self.key).output, value)
        for value in (-1, self.key.n, self.key.n + 1):
            for operation in (encrypt, decrypt):
                with self.assertRaises(RSAError):
                    operation(value, self.key)

    def test_modular_power_against_builtin(self):
        rng = random.Random(101)
        for _ in range(100):
            modulus = rng.randint(2, 10**12)
            base = rng.randrange(modulus)
            exponent = rng.randrange(10**12)
            result, _ = modular_power(base, exponent, modulus)
            self.assertEqual(result, pow(base, exponent, modulus))
        self.assertEqual(modular_power(0, 0, 7)[0], 1)
        self.assertEqual(modular_power(3, 0, 7)[0], 1)

    def test_modular_power_invalid_parameters(self):
        for args in ((0, -1, 7), (0, 10**12 + 1, 7), (0, 1, 1), (0, 1, 10**12 + 1),
                     (-1, 2, 7), (7, 2, 7), (1, True, 7)):
            with self.subTest(args=args), self.assertRaises(RSAError):
                modular_power(*args)

    def test_key_generation_matches_independent_inverse(self):
        for p, q in ((2, 5), (17, 11), (61, 53), (101, 251), (999983, 999979)):
            phi = (p - 1) * (q - 1)
            e = next(candidate for candidate in (3, 7, 17, 65537)
                     if 1 < candidate < phi and gcd(candidate, phi) == 1)
            generated = generate_key(p, q, e)
            self.assertEqual(generated.key.d, pow(e, -1, phi))

    def test_trace_known_intermediates(self):
        generated = generate_key(61, 53, 17)
        self.assertIn("3120 = 183 × 17 + 9", generated.steps[3].detail)
        self.assertIn("d = (-367) mod 3120 = 2753", generated.steps[-2].detail)
        result = encrypt(65, self.key)
        self.assertEqual(len(result.steps), 7)  # setup, 5 binary bits, final formula
        self.assertIn("10001", result.steps[0].detail)
        self.assertIn("R = 65", result.steps[1].detail)
        self.assertIn("65² mod 3233 = 992", result.steps[2].detail)
        self.assertIn("65^17 mod 3233 = 2790", result.steps[-1].detail)

    def test_all_residues_for_small_key(self):
        key = generate_key(17, 11, 7).key
        for value in range(key.n):
            self.assertEqual(decrypt(encrypt(value, key).output, key).output, value)

    def test_generated_examples(self):
        for _ in range(20):
            generated, value = generate_example()
            key = generated.key
            self.assertNotEqual(key.p, key.q)
            self.assertTrue(0 <= value < key.n)
            self.assertEqual(key.e * key.d % key.phi, 1)
            self.assertEqual(encrypt(value, key).output, pow(value, key.e, key.n))

    def test_invalid_key_and_mode(self):
        with self.assertRaises(RSAError):
            transform(65, self.key, "unknown")
        for key in (None, replace(self.key, d=2), replace(self.key, n=1),
                    replace(self.key, phi=1), replace(self.key, d=2753.0)):
            with self.subTest(key=key), self.assertRaises(RSAError):
                encrypt(65, key)


if __name__ == "__main__":
    unittest.main()
