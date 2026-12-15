"""Explicit GUI integration check; excluded from default headless discovery."""

import unittest
from unittest.mock import patch

from app.window import CryptoApp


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
        self.tab.load_example()
        self.app.update()

    def test_tabs_and_placeholder_navigation(self):
        self.assertEqual(len(self.app.notebook.tabs()), 4)
        for index in (1, 2, 3):
            self.app.notebook.select(index)
            self.app.update()
            self.assertIn("chưa triển khai", self.app.status.get())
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
        self.assertGreater(self.tab.canvas.bbox("all")[3], self.tab.canvas.winfo_height())
        self.tab.canvas.yview_moveto(1.0)
        self.app.update()
        self.assertLessEqual(self.tab.step_viewer.winfo_rooty() + self.tab.step_viewer.winfo_height(),
                             self.tab.canvas.winfo_rooty() + self.tab.canvas.winfo_height())
        self.app.withdraw()


if __name__ == "__main__":
    unittest.main()
