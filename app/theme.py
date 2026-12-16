"""Small, dependency-free visual theme."""

from tkinter import ttk


COLORS = {
    "background": "#F3F5F7", "surface": "#FFFFFF", "text": "#18283B",
    "muted": "#526478", "accent": "#16665E", "border": "#D6DFE8",
    "input": "#D9EAFB", "output": "#CBF0DD", "both": "#FFE2A9",
    "error": "#A32635",
}


def configure_theme(root):
    root.configure(background=COLORS["background"])
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=("Segoe UI", 10), foreground=COLORS["text"])
    style.configure("TFrame", background=COLORS["background"])
    style.configure("TLabel", background=COLORS["background"])
    style.configure("Muted.TLabel", foreground=COLORS["muted"])
    style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
    style.configure("Section.TLabel", font=("Segoe UI", 9, "bold"), foreground=COLORS["accent"])
    style.configure("Heading.TLabel", font=("Segoe UI", 11, "bold"))
    style.configure("Error.TLabel", foreground=COLORS["error"])
    style.configure("TLabelframe", background=COLORS["background"],
                    bordercolor=COLORS["border"])
    style.configure("TLabelframe.Label", background=COLORS["background"],
                    font=("Segoe UI", 10, "bold"))
    style.configure("TButton", padding=(10, 5))
    style.configure("Quiet.TButton", background=COLORS["background"], foreground=COLORS["muted"])
    style.configure("Primary.TButton", background=COLORS["accent"], foreground="white")
    style.map("Primary.TButton", background=[("active", "#104F49"),
                                              ("disabled", "#BBC8C5")])
    style.configure("TNotebook", background=COLORS["background"], borderwidth=0)
    style.configure("TNotebook.Tab", padding=(18, 7))
    style.map("TNotebook.Tab", background=[("selected", COLORS["surface"])],
              foreground=[("selected", COLORS["accent"])],
              padding=[("selected", (18, 7))])
    style.configure("Detail.TNotebook.Tab", padding=(10, 6))
    style.map("Detail.TNotebook.Tab", padding=[("selected", (10, 6))])
    style.configure("TEntry", padding=6)
