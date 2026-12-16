"""Explicit GUI integration check; excluded from default headless discovery."""

import unittest
from unittest.mock import patch

from app.window import CryptoApp
from tests.gui_aes import AESGuiTests
from tests.gui_workspace import WorkspaceGuiTests
from app.views.des_tab import BLOCK_MODE, TEXT_MODE
from app.algorithms.des import encrypt_cbc, has_odd_parity
from app.utils.des_envelope import pack_ciphertext, unpack_ciphertext


class GuiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = CryptoApp()
        cls.app.withdraw()
        cls.app.update()

    @classmethod
    def tearDownClass(cls):
        cls.app.destroy()

    def setUp(self):
        self.tab = self.app.playfair_tab
        self.app.notebook.select(0)
        self.tab.load_example()
        self.app.update()

    def test_tabs_and_navigation(self):
        self.assertEqual(len(self.app.notebook.tabs()), 4)
        self.app.notebook.select(3)
        self.app.update()
        self.assertIn("AES-128:", self.app.status.get())
        self.assertNotIn("chưa triển khai", self.app.status.get())
        self.app.notebook.select(0)

        self.app.notebook.select(1)
        self.app.update()
        self.assertIn("RSA:", self.app.status.get())
        self.assertNotIn("chưa triển khai", self.app.status.get())
        self.app.notebook.select(2)
        self.app.update()
        self.assertIn("DES:", self.app.status.get())
        self.assertNotIn("chưa triển khai", self.app.status.get())
        self.app.notebook.select(0)

    def test_encrypt_step_copy_reuse_decrypt(self):
        self.tab.run("encrypt")
        self.app.update()
        self.assertEqual(self.tab.output_panel.get(), "BMODZBXDNABEKUDMUIXMMOUVIF")
        self.assertEqual(self.tab.step_viewer.total, 13)
        self.assertEqual(self.tab.partial.get(), "BM")
        with patch.object(self.tab, "clipboard_clear") as clear, \
                patch.object(self.tab, "clipboard_append") as append:
            self.tab.copy_result()
            clear.assert_called_once_with()
            append.assert_called_once_with("BMODZBXDNABEKUDMUIXMMOUVIF")
        self.tab.step_viewer.move(1)
        self.assertEqual(self.tab.partial.get(), "BMOD")
        self.tab.step_viewer.move(-1)
        self.assertEqual(self.tab.partial.get(), "BM")
        self.tab.reuse_result()
        self.app.update()
        self.assertIsNone(self.tab.result)
        self.tab.run("decrypt")
        self.app.update()
        self.assertEqual(self.tab.output_panel.get(), "HIDETHEGOLDINTHETREXESTUMP")
        self.assertIn("giữ nguyên", self.tab.result_note.get())

    def test_stale_results_and_invalid_input(self):
        self.tab.run("encrypt")
        self.tab.key.set("NEW KEY")
        self.app.update()
        self.assertIsNone(self.tab.result)
        self.assertEqual(str(self.tab.copy_button["state"]), "disabled")
        self.assertIn("Kết quả cũ", self.tab.result_note.get())
        self.tab.input_panel.set("Tiếng Việt")
        self.tab.run("encrypt")
        self.assertIn("không hợp lệ", self.tab.data_error.get())
        self.assertEqual(self.tab.step_viewer.total, 0)

    def test_clear_key_validation_and_length_limit(self):
        self.tab.clear()
        self.assertEqual(self.tab.key.get(), "")
        self.assertEqual(self.tab.input_panel.get(), "")
        self.assertEqual(self.tab.output_panel.get(), "")
        self.tab.run("encrypt")
        self.assertIn("không được để trống", self.tab.key_error.get())
        self.tab.key.set("KEY")
        self.tab.input_panel.set("A" * 10001)
        self.tab.run("encrypt")
        self.assertIn("10.000", self.tab.data_error.get())

    def test_layout_at_minimum_size(self):
        self.app.geometry("1000x650")
        self.app.deiconify()
        self.app.update()
        self.tab.run("encrypt")
        self.app.update()
        self.assertLessEqual(self.tab.output_panel.winfo_rootx() + self.tab.output_panel.winfo_width(),
                             self.app.winfo_rootx() + self.app.winfo_width())
        self.tab.workspace.editor.canvas.yview_moveto(1.0)
        self.app.update()
        self.assertLessEqual(self.tab.step_viewer.winfo_rooty() + self.tab.step_viewer.winfo_height(),
                             self.tab.workspace.right.winfo_rooty() + self.tab.workspace.right.winfo_height())
        self.app.withdraw()


class RSAGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = CryptoApp()
        cls.app.withdraw()
        cls.app.update()

    @classmethod
    def tearDownClass(cls):
        cls.app.destroy()

    def setUp(self):
        self.tab = self.app.rsa_tab
        self.app.notebook.select(1)
        self.tab.load_example()
        self.app.update()

    def test_example_keys_and_key_steps(self):
        self.assertEqual(self.tab.metrics["n"].get(), "3233")
        self.assertEqual(self.tab.metrics["phi"].get(), "3120")
        self.assertEqual(self.tab.metrics["d"].get(), "2753")
        self.assertEqual(self.tab.public_key.get(), "(17, 3233)")
        self.assertEqual(self.tab.private_key.get(), "(2753, 3233)")
        self.assertEqual(self.tab.key_steps.label["text"], "Bước 1 / 9")
        self.tab.key_steps.move(3)
        self.assertIn("3120 = 183 × 17 + 9", self.tab.key_step_text.get())

    def test_encrypt_copy_reuse_and_decrypt(self):
        self.tab.run("encrypt")
        self.app.update()
        self.assertEqual(self.tab.output_panel.get(), "2790")
        self.assertEqual(self.tab.details.index("current"), 1)
        self.assertEqual(self.tab.operation_steps.total, 7)
        self.tab.operation_steps.move(2)
        self.assertIn("65² mod 3233 = 992", self.tab.operation_text.get())
        self.tab.operation_steps.move(-1)
        self.assertIn("R = 65", self.tab.operation_text.get())
        with patch.object(self.tab, "clipboard_clear") as clear, \
                patch.object(self.tab, "clipboard_append") as append:
            self.tab.copy_result()
            clear.assert_called_once_with()
            append.assert_called_once_with("2790")
        self.tab.reuse_result()
        self.app.update()
        self.assertEqual(self.tab.input_panel.get(), "2790")
        self.assertIsNone(self.tab.result)
        self.assertIsNotNone(self.tab.key_result)
        self.tab.run("decrypt")
        self.app.update()
        self.assertEqual(self.tab.output_panel.get(), "65")

    def test_zero_result_can_be_reused_and_copied(self):
        self.tab.input_panel.set("0")
        self.tab.run("encrypt")
        self.assertEqual(self.tab.output_panel.get(), "0")
        self.assertEqual(str(self.tab.copy_button["state"]), "normal")
        self.tab.reuse_result()
        self.assertEqual(self.tab.input_panel.get(), "0")
        self.tab.run("decrypt")
        self.assertEqual(self.tab.output_panel.get(), "0")

    def test_editing_key_invalidates_keys_results_and_traces(self):
        self.tab.run("encrypt")
        self.tab.parameters["p"].set("71")
        self.app.update()
        self.assertIsNone(self.tab.key_result)
        self.assertIsNone(self.tab.result)
        self.assertEqual(self.tab.metrics["n"].get(), "")
        self.assertEqual(self.tab.key_steps.total, 0)
        self.assertEqual(self.tab.operation_steps.total, 0)
        self.assertIn("Kết quả cũ", self.tab.result_note.get())
        for button in (self.tab.encrypt_button, self.tab.decrypt_button,
                       self.tab.copy_button, self.tab.reuse_button):
            self.assertEqual(str(button["state"]), "disabled")
        self.tab.run("encrypt")
        self.assertIn("tạo khóa", self.tab.key_error.get())
        self.tab.create_key()
        self.assertEqual(self.tab.key_result.key.n, 71 * 53)
        self.assertEqual(self.tab.key_error.get(), "")

    def test_editing_input_preserves_key_trace(self):
        self.tab.run("encrypt")
        previous_key = self.tab.key_result
        self.tab.input_panel.set("66")
        self.app.update()
        self.assertIs(self.tab.key_result, previous_key)
        self.assertIsNone(self.tab.result)
        self.assertGreater(self.tab.key_steps.total, 0)
        self.assertEqual(self.tab.operation_steps.total, 0)
        self.assertEqual(str(self.tab.encrypt_button["state"]), "normal")
        self.assertEqual(str(self.tab.copy_button["state"]), "disabled")

    def test_key_errors_are_inline(self):
        for field, value, expected in (("p", "4", "không phải số nguyên tố"),
                                       ("q", "61", "khác nhau"),
                                       ("e", "12", "nguyên tố cùng nhau"),
                                       ("p", "", "không được để trống"),
                                       ("q", "1000001", "1.000.000"),
                                       ("e", "9" * 10000, "13 chữ số")):
            with self.subTest(field=field, value=value[:20]):
                self.tab.load_example()
                self.tab.parameters[field].set(value)
                self.tab.create_key()
                self.assertIsNone(self.tab.key_result)
                self.assertIn(expected, self.tab.key_error.get())

    def test_invalid_data_and_correction(self):
        for value in ("", "-1", "1.5", "A", "1_000", "６５", "3233", "9" * 10000):
            with self.subTest(value=value[:20]):
                self.tab.input_panel.set(value)
                self.tab.run("encrypt")
                self.assertIsNone(self.tab.result)
                self.assertTrue(self.tab.data_error.get())
        self.tab.input_panel.set(" 65 ")
        self.tab.run("encrypt")
        self.assertEqual(self.tab.data_error.get(), "")
        self.assertEqual(self.tab.output_panel.get(), "2790")

    def test_generated_example_and_clear(self):
        self.tab.random_example()
        self.app.update()
        original = self.tab.input_panel.get()
        self.tab.run("encrypt")
        self.tab.reuse_result()
        self.tab.run("decrypt")
        self.assertEqual(self.tab.output_panel.get(), original)
        self.tab.clear()
        self.assertTrue(all(variable.get() == "" for variable in self.tab.parameters.values()))
        self.assertIsNone(self.tab.key_result)
        self.assertEqual(self.tab.input_panel.get(), "")
        self.assertEqual(self.tab.output_panel.get(), "")

    def test_layout_at_minimum_size(self):
        self.app.geometry("1000x650")
        self.app.deiconify()
        self.tab.run("encrypt")
        self.app.update()
        right_edge = self.app.winfo_rootx() + self.app.winfo_width()
        self.assertLessEqual(self.tab.output_panel.winfo_rootx() + self.tab.output_panel.winfo_width(), right_edge)
        self.assertLessEqual(self.tab.details.winfo_rootx() + self.tab.details.winfo_width(), right_edge)
        self.tab.workspace.editor.canvas.yview_moveto(1.0)
        self.app.update()
        self.assertLessEqual(self.tab.operation_steps.winfo_rooty() + self.tab.operation_steps.winfo_height(),
                             self.tab.workspace.right.winfo_rooty() + self.tab.workspace.right.winfo_height())
        self.app.withdraw()


class DESGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = CryptoApp()
        cls.app.withdraw()
        cls.app.update()

    @classmethod
    def tearDownClass(cls):
        cls.app.destroy()

    def setUp(self):
        self.tab = self.app.des_tab
        self.app.notebook.select(2)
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
        self.assertEqual(self.tab.output_panel.get(), "85E813540F0AB405")
        self.assertEqual(self.tab.steps.total, 18)
        self.assertIn("CC00CCFFF0AAF0AA", self.tab.step_text.get())
        self.tab.steps.move(1)
        self.assertIn("EF4A6544", self.tab.step_text.get())
        self.tab.show_sboxes.set(True)
        self.tab.show_step(1)
        self.assertIn("S1: 011000", self.tab.step_text.get())
        self.tab.key_steps.move(1)
        self.assertIn("1B02EFFC7072", self.tab.key_text.get())
        self.tab.reuse_result()
        self.tab.run("decrypt")
        self.app.update()
        self.assertEqual(self.tab.output_panel.get(), "0123456789ABCDEF")
        self.tab.steps.move(1)
        self.assertIn("K16", self.tab.step_title["text"])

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
        with patch("app.views.des_tab.token_bytes", side_effect=[bytes(8), bytes([1]) * 8]):
            self.tab.run("encrypt")
            first = unpack_ciphertext(self.tab.output_panel.get())
            self.tab.run("encrypt")
            second = unpack_ciphertext(self.tab.output_panel.get())
        self.assertNotEqual(first.iv, second.iv)
        self.assertNotEqual(first.ciphertext, second.ciphertext)

    def test_explicit_iv_and_generated_controls(self):
        self.text_mode()
        self.tab.auto_iv.set(False)
        self.tab.iv.set("1234567890ABCDEF")
        with patch("app.views.des_tab.token_bytes") as random:
            self.tab.run("encrypt")
            random.assert_not_called()
        self.assertEqual(unpack_ciphertext(self.tab.output_panel.get()).iv.hex().upper(), "1234567890ABCDEF")
        self.tab.new_key()
        self.assertTrue(has_odd_parity(bytes.fromhex(self.tab.key.get())))
        self.assertIsNone(self.tab.result)
        self.tab.new_iv()
        self.assertEqual(len(bytes.fromhex(self.tab.iv.get())), 8)
        self.assertFalse(self.tab.auto_iv.get())

    def test_invalid_key_block_and_iv(self):
        self.tab.key.set("not hex")
        self.tab.run("encrypt")
        self.assertTrue(self.tab.key_error.get())
        self.assertIsNone(self.tab.result)
        self.tab.load_example()
        self.tab.input_panel.set("01")
        self.tab.run("encrypt")
        self.assertIn("8 byte", self.tab.data_error.get())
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
        iv = bytes(8)
        cipher = encrypt_cbc(b"hello", key, iv).output
        self.tab.input_panel.set(pack_ciphertext(cipher, bytes(7) + b"\xff"))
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


if __name__ == "__main__":
    unittest.main()
