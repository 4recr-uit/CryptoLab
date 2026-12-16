"""Behavior checks for split panes, direct navigation and contextual controls."""

import unittest

from app.window import CryptoApp
from app.views.aes_tab import BLOCK_MODE, TEXT_MODE


class WorkspaceGuiTests(unittest.TestCase):
    def setUp(self):
        self.app = CryptoApp()
        self.app.geometry("1000x650")
        self.callback_errors = []
        self.app.report_callback_exception = lambda *error: self.callback_errors.append(error)
        self.app.update()

    def tearDown(self):
        self.app.destroy()
        self.assertEqual(self.callback_errors, [])

    def assert_inside(self, widget, container):
        self.assertTrue(widget.winfo_ismapped())
        self.assertGreaterEqual(widget.winfo_rootx(), container.winfo_rootx())
        self.assertGreaterEqual(widget.winfo_rooty(), container.winfo_rooty())
        self.assertLessEqual(widget.winfo_rootx() + widget.winfo_width(),
                             container.winfo_rootx() + container.winfo_width())
        self.assertLessEqual(widget.winfo_rooty() + widget.winfo_height(),
                             container.winfo_rooty() + container.winfo_height())

    def test_actions_results_and_navigation_stay_visible_on_resize(self):
        for size in ("1000x650", "1240x820"):
            self.app.geometry(size)
            for index, tab in enumerate(self.app.tabs):
                with self.subTest(size=size, tab=index):
                    self.app.notebook.select(index)
                    tab.run("encrypt")
                    self.app.update()
                    for widget in (tab.encrypt_button, tab.decrypt_button, tab.output_panel,
                                   tab.copy_button, tab.reuse_button):
                        self.assert_inside(widget, tab.workspace.left)
                    self.assert_inside(tab.workspace.right, self.app)
                    self.assertLess(tab.workspace.left.winfo_rootx(), tab.workspace.right.winfo_rootx())
                    for page_id in tab.details.tabs():
                        tab.details.select(page_id)
                        self.app.update()
                        page = tab.nametowidget(page_id)
                        for nav in page.navigation.winfo_children():
                            self.assert_inside(nav.previous, tab.workspace.right)
                            self.assert_inside(nav.next, tab.workspace.right)
                            self.assert_inside(nav.selector, tab.workspace.right)
                            page.scroll.canvas.yview_moveto(1)
                            self.app.update()
                            self.assert_inside(nav, tab.workspace.right)

    def test_direct_selection_updates_traces_and_stale_state_disables_it(self):
        for index, tab in enumerate(self.app.tabs):
            with self.subTest(tab=index):
                self.app.notebook.select(index)
                tab.run("encrypt")
                nav = tab.step_viewer if index == 0 else tab.operation_steps if index == 1 else tab.steps
                nav.selection.set(str(nav.total))
                nav.selector.event_generate("<<ComboboxSelected>>")
                self.app.update()
                self.assertEqual(nav.index, nav.total - 1)
                self.assertEqual(str(nav.next["state"]), "disabled")
                if index == 0:
                    self.assertEqual(tab.partial.get(), tab.output_panel.get())
                elif index == 1:
                    self.assertIn("Kết quả mã hóa", tab.operation_title["text"])
                elif index == 2:
                    self.assertIn("IP⁻¹", tab.step_title["text"])
                else:
                    self.assertIn("Vòng 10", tab.step_title["text"])
                nav.previous.invoke()
                self.assertEqual(nav.index, nav.total - 2)
                tab.input_panel.set("changed")
                self.app.update()
                self.assertEqual(str(nav.selector["state"]), "disabled")
                self.assertEqual(nav.selection.get(), "")

    def test_cbc_options_hidden_in_block_mode_and_invalid_iv_is_revealed(self):
        for index in (2, 3):
            tab = self.app.tabs[index]
            self.app.notebook.select(index)
            self.app.update()
            self.assertFalse(tab.block_controls.cbc.winfo_ismapped())
            tab.work_mode.set(TEXT_MODE)
            tab.load_example()
            self.app.update()
            self.assertTrue(tab.block_controls.cbc.winfo_ismapped())
            self.assertFalse(tab.block_controls.advanced.expanded)
            tab.auto_iv.set(False)
            tab.iv.set("00")
            tab.run("encrypt")
            self.app.update()
            self.assertIn("IV", tab.data_error.get())
            self.assertTrue(tab.block_controls.advanced.expanded)
            self.assert_inside(tab.iv_entry, tab.workspace.editor.canvas)
            tab.work_mode.set(BLOCK_MODE)
            self.app.update()
            self.assertFalse(tab.block_controls.cbc.winfo_ismapped())

    def test_scroll_regions_are_independent_and_keep_actions_fixed(self):
        tab = self.app.aes_tab
        self.app.notebook.select(3)
        tab.work_mode.set(TEXT_MODE)
        tab.load_example()
        tab.run("encrypt")
        tab.block_controls.advanced.toggle()
        self.app.update()
        left = tab.workspace.editor.canvas
        right = tab.round_page.scroll.canvas
        left.yview_moveto(0)
        right.yview_moveto(0)
        self.app.update()
        nav_y, action_y = tab.steps.winfo_rooty(), tab.encrypt_button.winfo_rooty()
        right_before = right.yview()
        tab.block_controls.event_generate("<MouseWheel>", delta=-120)
        self.app.update()
        self.assertGreater(left.yview()[0], 0)
        self.assertEqual(right.yview(), right_before)
        left_before = left.yview()
        tab.step_title.event_generate("<MouseWheel>", delta=-120)
        self.app.update()
        self.assertGreater(right.yview()[0], 0)
        self.assertEqual(left.yview(), left_before)
        self.assertEqual(tab.steps.winfo_rooty(), nav_y)
        self.assertEqual(tab.encrypt_button.winfo_rooty(), action_y)

    def test_sash_resize_preserves_usable_controls(self):
        self.app.notebook.select(3)
        tab = self.app.aes_tab
        self.app.geometry("1240x820")
        self.app.update()
        panes = tab.workspace.panes
        panes.sash_place(0, 540, 0)
        panes.event_generate("<ButtonRelease-1>", x=540, y=20)
        self.app.update()
        self.app.geometry("1000x650")
        self.app.update()
        self.assertGreaterEqual(tab.workspace.left.winfo_width(), 330)
        self.assertGreaterEqual(tab.workspace.right.winfo_width(), 500)
        self.assert_inside(tab.copy_button, tab.workspace.left)
        self.assert_inside(tab.steps, tab.workspace.right)
