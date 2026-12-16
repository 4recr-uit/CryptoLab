"""AES desktop integration tests, collected by gui_smoke.py."""

import unittest
from unittest.mock import patch

from app.window import CryptoApp
from app.views.aes_tab import BLOCK_MODE, TEXT_MODE
from app.algorithms.aes import encrypt_cbc
from app.utils.aes_envelope import pack_ciphertext, unpack_ciphertext


class AESGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = CryptoApp()
        cls.app.withdraw()
        cls.app.update()

    @classmethod
    def tearDownClass(cls):
        cls.app.destroy()

    def setUp(self):
        self.tab = self.app.aes_tab
        self.app.notebook.select(3)
        self.tab.work_mode.set(BLOCK_MODE)
        self.tab.load_example()
        self.app.update()

    def text_mode(self):
        self.tab.work_mode.set(TEXT_MODE)
        self.tab.load_example()
        self.app.update()

    def test_block_encrypt_steps_key_schedule_and_decrypt(self):
        self.tab.run("encrypt")
        self.app.update()
        self.assertEqual(self.tab.output_panel.get(), "69C4E0D86A7B0430D8CDB78070B4C55A")
        self.assertEqual(self.tab.steps.total, 40)
        self.assertEqual(self.tab.key_steps.total, 11)
        self.assertEqual(self.tab.before_matrix.cells[1, 0]["text"], "11")
        self.assertEqual(self.tab.after_matrix.cells[1, 0]["text"], "10")
        self.assertEqual(self.tab.round_key_matrix.cells[0, 1]["text"], "04")
        self.tab.steps.move(1)
        self.assertIn("SubBytes", self.tab.step_title["text"])
        self.assertIn("63CAB7040953D051CD60E0E7BA70E18C", self.tab.step_text.get())
        self.assertEqual(self.tab.round_key_matrix.cells[0, 0]["text"], "·")
        self.tab.key_steps.move(1)
        self.assertIn("D6AA74FDD2AF72FADAA678F1D6AB76FE", self.tab.key_text.get())
        self.assertIn("RotWord=0D0E0F0C", self.tab.key_text.get())
        self.assertEqual(self.tab.key_matrix.cells[0, 0]["text"], "D6")
        self.tab.show_step(39)
        self.assertIn("Vòng 10", self.tab.step_title["text"])
        self.assertIn("Vòng cuối không có", self.tab.step_text.get())
        self.tab.reuse_result()
        self.tab.run("decrypt")
        self.app.update()
        self.assertEqual(self.tab.output_panel.get(), "00112233445566778899AABBCCDDEEFF")
        self.assertIn("K10", self.tab.step_text.get())
        self.tab.steps.move(1)
        self.assertIn("InvShiftRows", self.tab.step_title["text"])
        self.tab.show_step(39)
        self.assertIn("K0", self.tab.step_text.get())

    def test_text_round_trip_hex_and_base64(self):
        self.text_mode()
        original = "  Xin chào! 🔐\nNhóm 11\t "
        for encoding in ("Hex", "Base64"):
            with self.subTest(encoding=encoding):
                self.tab.cipher_encoding.set(encoding)
                self.tab.input_panel.set(original)
                self.tab.run("encrypt")
                self.app.update()
                packet = unpack_ciphertext(self.tab.output_panel.get())
                self.assertEqual(packet.encoding, encoding)
                self.assertEqual(packet.iv.hex().upper(), self.tab.iv.get())
                self.assertGreater(len(self.tab.block_results), 1)
                self.tab.block_number.set("2")
                self.tab._select_block()
                self.assertIn("Khối 2/", self.tab.block_summary.get())
                self.assertEqual(self.tab.steps.index, 0)
                self.tab.reuse_result()
                # Decryption must use metadata in the packet, not these current controls.
                self.tab.iv.set("BAD IV")
                self.tab.cipher_encoding.set("Hex" if encoding == "Base64" else "Base64")
                self.tab.run("decrypt")
                self.app.update()
                self.assertEqual(self.tab.output_panel.get(), original)
                self.assertEqual(self.tab.cipher_encoding.get(), encoding)
                self.assertEqual(self.tab.iv.get(), packet.iv.hex().upper())

    def test_fresh_iv_on_each_text_encryption(self):
        self.text_mode()
        with patch("app.views.aes_tab.token_bytes", side_effect=[bytes(16), bytes([1]) * 16]):
            self.tab.run("encrypt")
            first = unpack_ciphertext(self.tab.output_panel.get())
            self.tab.run("encrypt")
            second = unpack_ciphertext(self.tab.output_panel.get())
        self.assertNotEqual(first.iv, second.iv)
        self.assertNotEqual(first.ciphertext, second.ciphertext)

    def test_explicit_iv_and_generated_controls(self):
        self.text_mode()
        self.tab.auto_iv.set(False)
        self.tab.iv.set("000102030405060708090A0B0C0D0E0F")
        with patch("app.views.aes_tab.token_bytes") as random:
            self.tab.run("encrypt")
            random.assert_not_called()
        self.assertEqual(unpack_ciphertext(self.tab.output_panel.get()).iv.hex().upper(), "000102030405060708090A0B0C0D0E0F")
        self.tab.new_key()
        self.assertEqual(len(bytes.fromhex(self.tab.key.get())), 16)
        self.assertIsNone(self.tab.result)
        self.tab.new_iv()
        self.assertEqual(len(bytes.fromhex(self.tab.iv.get())), 16)
        self.assertFalse(self.tab.auto_iv.get())

    def test_invalid_key_block_and_iv(self):
        self.tab.key.set("not hex")
        self.tab.run("encrypt")
        self.assertTrue(self.tab.key_error.get())
        self.assertIsNone(self.tab.result)
        self.tab.load_example()
        self.tab.input_panel.set("01")
        self.tab.run("encrypt")
        self.assertIn("16 byte", self.tab.data_error.get())
        self.text_mode()
        self.tab.auto_iv.set(False)
        self.tab.iv.set("00")
        self.tab.run("encrypt")
        self.assertIn("IV", self.tab.data_error.get())

    def test_empty_text_result_can_be_copied_and_reused(self):
        self.text_mode()
        self.tab.input_panel.set("")
        self.tab.run("encrypt")
        self.tab.reuse_result()
        self.tab.run("decrypt")
        self.app.update()
        self.assertEqual(self.tab.output_panel.get(), "")
        self.assertIsNotNone(self.tab.result)
        with patch.object(self.tab, "clipboard_clear") as clear, \
                patch.object(self.tab, "clipboard_append") as append:
            self.tab.copy_result()
            clear.assert_called_once_with()
            append.assert_called_once_with("")
        self.tab.reuse_result()
        self.assertIsNone(self.tab.result)

    def test_invalid_packet_padding_and_utf8(self):
        self.text_mode()
        self.tab.input_panel.set("not JSON")
        self.tab.run("decrypt")
        self.assertIn("JSON", self.tab.data_error.get())
        key = bytes.fromhex(self.tab.key.get())
        iv = bytes(16)
        cipher = encrypt_cbc(b"hello", key, iv).output
        self.tab.input_panel.set(pack_ciphertext(cipher, bytes(15) + b"\xff"))
        self.tab.run("decrypt")
        self.assertIn("Padding", self.tab.data_error.get())
        cipher = encrypt_cbc(b"\xff", key, iv).output
        self.tab.input_panel.set(pack_ciphertext(cipher, iv))
        self.tab.run("decrypt")
        self.assertIn("UTF-8", self.tab.data_error.get())
        self.assertIsNone(self.tab.result)
        self.assertEqual(self.tab.steps.total, 0)

    def test_byte_limit_counts_utf8_not_characters(self):
        self.text_mode()
        self.tab.input_panel.set("á" * 2049)
        self.tab.run("encrypt")
        self.assertIn("4096", self.tab.data_error.get())
        self.assertIsNone(self.tab.result)

    def test_changes_disable_stale_result_and_traces(self):
        mutations = (
            lambda: self.tab.key.set("0123456789ABCDEF"),
            lambda: self.tab.input_panel.set("1111111111111111"),
            lambda: self.tab.work_mode.set(TEXT_MODE),
            lambda: self.tab.cipher_encoding.set("Base64"),
        )
        for mutate in mutations:
            self.tab.work_mode.set(BLOCK_MODE)
            self.tab.load_example()
            self.tab.run("encrypt")
            mutate()
            self.app.update()
            self.assertIsNone(self.tab.result)
            self.assertEqual(self.tab.steps.total, 0)
            self.assertEqual(self.tab.key_steps.total, 0)
            self.assertIn("Kết quả cũ", self.tab.result_note.get())
            self.assertEqual(str(self.tab.copy_button["state"]), "disabled")

    def test_clear(self):
        self.tab.run("encrypt")
        self.tab.clear()
        self.assertEqual(self.tab.key.get(), "")
        self.assertEqual(self.tab.iv.get(), "")
        self.assertEqual(self.tab.input_panel.get(), "")
        self.assertEqual(self.tab.output_panel.get(), "")
        self.assertIsNone(self.tab.result)

    def test_layout_at_minimum_size(self):
        self.app.geometry("1000x650")
        self.app.deiconify()
        self.text_mode()
        self.tab.run("encrypt")
        self.app.update()
        right_edge = self.app.winfo_rootx() + self.app.winfo_width()
        self.assertLessEqual(self.tab.output_panel.winfo_rootx() + self.tab.output_panel.winfo_width(), right_edge)
        self.assertLessEqual(self.tab.details.winfo_rootx() + self.tab.details.winfo_width(), right_edge)
        self.tab.workspace.editor.canvas.yview_moveto(1.0)
        self.app.update()
        self.assertLessEqual(self.tab.steps.winfo_rooty() + self.tab.steps.winfo_height(),
                             self.tab.workspace.right.winfo_rooty() + self.tab.workspace.right.winfo_height())
        self.app.withdraw()


