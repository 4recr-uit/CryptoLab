"""Resizable two-pane workspace and independently scrollable explanations."""

import tkinter as tk
from tkinter import ttk

from app.theme import COLORS
from app.widgets.text_panel import TextPanel


class WrappedLabel(ttk.Label):
    """Wrap to the allocated width rather than forcing the pane to grow."""

    def __init__(self, master, **kwargs):
        super().__init__(master, wraplength=280, justify="left", **kwargs)
        self.bind("<Configure>", self._wrap)

    def _wrap(self, event):
        width = max(80, event.width - 4)
        if int(self.cget("wraplength")) != width:
            self.configure(wraplength=width)


class ScrollPane(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.canvas = tk.Canvas(self, highlightthickness=0, width=1, height=1,
                                background=COLORS["background"])
        self.scrollbar = ttk.Scrollbar(self, command=self._user_scroll)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.body = ttk.Frame(self.canvas, padding=(4, 2, 10, 6))
        self.window_id = self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.body.bind("<Configure>", self._content_size)
        self.canvas.bind("<Configure>", self._viewport_size)
        self._reveal_job = None
        self._reveal_target = None
        self._event_root = self.winfo_toplevel()
        self._bindings = [(event, self._event_root.bind(event, callback, add="+")) for event, callback in (
            ("<MouseWheel>", self._wheel), ("<Button-4>", self._wheel),
            ("<Button-5>", self._wheel), ("<FocusIn>", self._focus), ("<Map>", self._mapped))]

    def _content_size(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self._schedule_reveal()

    def _viewport_size(self, event):
        self.canvas.itemconfigure(self.window_id, width=event.width)
        self._schedule_reveal()

    def _user_scroll(self, *args):
        self._reveal_target = None
        self.canvas.yview(*args)

    def _owns(self, widget):
        return str(widget).startswith(str(self.body) + ".") or widget in (self.body, self.canvas)

    def _wheel(self, event):
        if not self._owns(event.widget) or isinstance(event.widget, (tk.Text, ttk.Combobox)):
            return
        bounds = self.canvas.bbox("all")
        if bounds and bounds[3] > self.canvas.winfo_height():
            self._reveal_target = None
            delta = -1 if event.num == 4 else 1 if event.num == 5 else -int(event.delta / 120)
            self.canvas.yview_scroll(delta, "units")

    def _focus(self, event):
        if self._owns(event.widget):
            self.reveal(event.widget)

    def _mapped(self, event):
        if self._owns(event.widget):
            self._schedule_reveal()

    def reveal(self, widget):
        self._reveal_target = widget
        self._schedule_reveal()

    def _schedule_reveal(self):
        if self._reveal_target is None:
            return
        if self._reveal_job is not None:
            self.after_cancel(self._reveal_job)
        self._reveal_job = self.after_idle(self._reveal_now)

    def _reveal_now(self):
        self._reveal_job = None
        widget = self._reveal_target
        if widget is None or not widget.winfo_exists() or not widget.winfo_ismapped():
            return
        top = widget.winfo_rooty() - self.body.winfo_rooty()
        bottom = top + widget.winfo_height()
        visible_top = self.canvas.canvasy(0)
        height = self.canvas.winfo_height()
        if top < visible_top - 1 or bottom > visible_top + height + 1:
            target = top if top < visible_top or widget.winfo_height() >= height else bottom - height
            self.canvas.yview_moveto(max(0, target) / max(1, self.body.winfo_height()))

    def destroy(self):
        if self._reveal_job is not None:
            self.after_cancel(self._reveal_job)
        for name, binding in self._bindings:
            self._event_root.unbind(name, binding)
        super().destroy()


class InlineMessage(ttk.Frame):
    """Reserve no vertical space until a field has a message."""

    def __init__(self, master, variable):
        super().__init__(master)
        self.label = WrappedLabel(self, textvariable=variable, style="Error.TLabel")
        self.variable = variable
        self._trace = variable.trace_add("write", self._refresh)
        self._refresh()

    def _refresh(self, *_args):
        if self.variable.get():
            self.label.pack(fill="x", pady=3)
        else:
            self.label.pack_forget()

    def destroy(self):
        self.variable.trace_remove("write", self._trace)
        super().destroy()


class Disclosure(ttk.Frame):
    def __init__(self, master, title):
        super().__init__(master)
        self.title = title
        self.expanded = False
        self.button = ttk.Button(self, text=f"▸ {title}", style="Quiet.TButton", command=self.toggle)
        self.button.pack(anchor="w")
        self.body = ttk.Frame(self, padding=(4, 6, 0, 4))

    def toggle(self):
        self.expanded = not self.expanded
        self.button.configure(text=f"{'▾' if self.expanded else '▸'} {self.title}")
        if self.expanded:
            self.body.pack(fill="x")
        else:
            self.body.pack_forget()


class DetailPage(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=(8, 10, 8, 8))
        self.navigation = ttk.Frame(self)
        self.navigation.pack(side="bottom", fill="x", pady=(8, 0))
        self.scroll = ScrollPane(self)
        self.scroll.pack(fill="both", expand=True)
        self.body = self.scroll.body


class Workspace(ttk.Frame):
    def __init__(self, master, title, on_example, on_clear):
        super().__init__(master, padding=(0, 8, 0, 0))
        self.pack(fill="both", expand=True)
        self.toolbar = ttk.Frame(self)
        self.toolbar.pack(fill="x", pady=(0, 10))
        ttk.Label(self.toolbar, text=title, style="Heading.TLabel").pack(side="left")
        ttk.Button(self.toolbar, text="Xóa dữ liệu", style="Quiet.TButton", command=on_clear).pack(side="right")
        ttk.Button(self.toolbar, text="Nạp ví dụ", command=on_example).pack(side="right", padx=8)
        self.panes = tk.PanedWindow(self, orient="horizontal", sashwidth=8, sashpad=3,
                                    background=COLORS["border"], borderwidth=0,
                                    sashrelief="flat", opaqueresize=True)
        self.panes.pack(fill="both", expand=True)
        self.left = ttk.Frame(self.panes, padding=(8, 8, 8, 4))
        self.right = ttk.Frame(self.panes, padding=(8, 8, 8, 4))
        self.panes.add(self.left, minsize=330, stretch="always")
        self.panes.add(self.right, minsize=500, stretch="always")
        self._ratio = .38
        self.panes.bind("<Configure>", self._resize)
        self.panes.bind("<ButtonRelease-1>", self._remember_ratio)
        ttk.Label(self.left, text="THIẾT LẬP & DỮ LIỆU", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(self.right, text="KHÁM PHÁ THUẬT TOÁN", style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        self.bottom = ttk.Frame(self.left)
        self.bottom.pack(side="bottom", fill="x")
        self.editor = ScrollPane(self.left)
        self.editor.pack(fill="both", expand=True)
        self.settings = self.editor.body
        self.details = ttk.Notebook(self.right, style="Detail.TNotebook")
        self.details.pack(fill="both", expand=True)

    def _resize(self, event):
        if event.width > 850:
            self.panes.sash_place(0, min(event.width - 515, max(330, int(event.width * self._ratio))), 0)

    def _remember_ratio(self, _event):
        self._ratio = self.panes.sash_coord(0)[0] / max(1, self.panes.winfo_width())

    def add_io(self, owner, on_change, *, title="DỮ LIỆU ĐẦU VÀO", height=3):
        owner.input_panel = TextPanel(self.settings, title, on_change=on_change, height=height)
        owner.input_panel.pack(fill="x", pady=(10, 0))
        actions = ttk.Frame(self.bottom)
        actions.pack(fill="x", pady=(8, 4))
        owner.encrypt_button = ttk.Button(actions, text="Mã hóa", style="Primary.TButton",
                                         command=lambda: owner.run("encrypt"))
        owner.encrypt_button.pack(side="left", fill="x", expand=True)
        owner.decrypt_button = ttk.Button(actions, text="Giải mã", command=lambda: owner.run("decrypt"))
        owner.decrypt_button.pack(side="left", fill="x", expand=True, padx=(8, 0))
        InlineMessage(self.bottom, owner.data_error).pack(fill="x")
        ttk.Separator(self.bottom).pack(fill="x", pady=6)
        owner.output_panel = TextPanel(self.bottom, "KẾT QUẢ", readonly=True, height=2)
        owner.output_panel.pack(fill="x")
        WrappedLabel(self.bottom, textvariable=owner.result_note, style="Muted.TLabel").pack(fill="x", pady=4)
        output_actions = ttk.Frame(self.bottom)
        output_actions.pack(fill="x")
        owner.copy_button = ttk.Button(output_actions, text="Sao chép", command=owner.copy_result, state="disabled")
        owner.copy_button.pack(side="left")
        owner.reuse_button = ttk.Button(output_actions, text="Dùng làm đầu vào", command=owner.reuse_result,
                                       state="disabled")
        owner.reuse_button.pack(side="left", padx=6)

    def page(self, title):
        page = DetailPage(self.details)
        self.details.add(page, text=title)
        return page
