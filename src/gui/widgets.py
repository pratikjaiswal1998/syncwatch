import tkinter as tk
from src.gui.theme import Mocha


def label(parent, text, size=11, bold=False, color=None):
    return tk.Label(parent, text=text,
                    font=("Segoe UI", size, "bold" if bold else "normal"),
                    bg=Mocha.BASE, fg=color or Mocha.TEXT)


def button(parent, text, command, accent=False, width=18):
    bg = Mocha.MAUVE if accent else Mocha.SURFACE0
    fg = Mocha.BASE if accent else Mocha.TEXT
    return tk.Button(parent, text=text, command=command,
                     bg=bg, fg=fg,
                     activebackground=Mocha.LAVENDER, activeforeground=Mocha.BASE,
                     font=("Segoe UI", 10, "bold" if accent else "normal"),
                     relief="flat", cursor="hand2", width=width, pady=7)


def entry(parent, textvariable=None, show=None, font_size=11, mono=False):
    family = "Courier New" if mono else "Segoe UI"
    wrap = tk.Frame(parent, bg=Mocha.SURFACE1, pady=2)
    e = tk.Entry(wrap, textvariable=textvariable, show=show,
                 bg=Mocha.SURFACE0, fg=Mocha.TEXT, insertbackground=Mocha.TEXT,
                 font=(family, font_size), relief="flat", bd=4)
    e.pack(fill="x", padx=2, pady=2)
    return wrap, e


def divider(parent):
    tk.Frame(parent, bg=Mocha.SURFACE0, height=1).pack(fill="x", padx=40, pady=12)
