import tkinter as tk
from typing import Callable

from src.gui.theme import Mocha
from src.gui import widgets


class HostView:
    """Host session screen — room code display, peer status, browser controls."""

    def __init__(self, parent: tk.Tk, on_open_browser: Callable,
                 on_reset_browser: Callable, on_end_session: Callable):
        self._parent = parent
        self.frame = tk.Frame(parent, bg=Mocha.BASE)
        self._on_open_browser = on_open_browser
        self._on_reset_browser = on_reset_browser
        self._on_end_session = on_end_session
        self._build()

    def _build(self):
        v = self.frame

        tk.Label(v, text="Hosting Session", font=("Segoe UI", 18, "bold"),
                 bg=Mocha.BASE, fg=Mocha.MAUVE).pack(pady=(20, 4))

        self._status_var = tk.StringVar(value="Starting tunnel\u2026")
        tk.Label(v, textvariable=self._status_var,
                 font=("Segoe UI", 9), bg=Mocha.BASE, fg=Mocha.SUBTEXT0).pack()

        tk.Label(v, text="Room Code", font=("Segoe UI", 9),
                 bg=Mocha.BASE, fg=Mocha.SUBTEXT1).pack(pady=(14, 0))
        code_wrap = tk.Frame(v, bg=Mocha.SURFACE0, pady=8, padx=10)
        code_wrap.pack(padx=40, pady=4, fill="x")
        self._room_code_var = tk.StringVar(value="Generating\u2026")
        tk.Label(code_wrap, textvariable=self._room_code_var,
                 font=("Courier New", 8), bg=Mocha.SURFACE0, fg=Mocha.GREEN,
                 wraplength=320, justify="left").pack()

        widgets.button(v, "Copy Room Code", self._copy_room_code).pack(pady=(2, 14))

        self._peer_var = tk.StringVar(value="Waiting for friend\u2026")
        self._peer_lbl = tk.Label(v, textvariable=self._peer_var,
                                   font=("Segoe UI", 11), bg=Mocha.BASE, fg=Mocha.YELLOW)
        self._peer_lbl.pack(pady=(0, 14))

        bf = tk.Frame(v, bg=Mocha.BASE)
        bf.pack()
        widgets.button(bf, "Open Browser", self._on_open_browser, accent=True, width=14).pack(side="left", padx=4)
        widgets.button(bf, "Reset Browser", self._on_reset_browser, width=14).pack(side="left", padx=4)

        self._browser_var = tk.StringVar(value="Browser: Closed")
        tk.Label(v, textvariable=self._browser_var,
                 font=("Segoe UI", 9), bg=Mocha.BASE, fg=Mocha.OVERLAY0).pack(pady=(6, 0))

        self._sync_var = tk.StringVar(value="\u2b24  Not syncing")
        self._sync_lbl = tk.Label(v, textvariable=self._sync_var,
                                   font=("Segoe UI", 9), bg=Mocha.BASE, fg=Mocha.OVERLAY0)
        self._sync_lbl.pack(pady=4)

        widgets.divider(v)
        widgets.button(v, "End Session", self._on_end_session, width=20).pack()

    def _copy_room_code(self):
        code = self._room_code_var.get()
        if code and "\u2026" not in code:
            self._parent.clipboard_clear()
            self._parent.clipboard_append(code)
            self._status_var.set("Copied!")
            self._parent.after(2000, lambda: self._status_var.set("Share the code with your friend"))

    def set_status(self, text: str):
        self._status_var.set(text)

    def set_room_code(self, code: str):
        self._room_code_var.set(code)

    def set_peer_connected(self, name: str):
        self._peer_var.set(f"\u2713  {name} is connected!")
        self._peer_lbl.configure(fg=Mocha.GREEN)

    def set_peer_disconnected(self, name: str):
        self._peer_var.set(f"\u26a0  {name} disconnected")
        self._peer_lbl.configure(fg=Mocha.YELLOW)

    def set_browser_status(self, is_open: bool):
        self._browser_var.set("Browser: Open" if is_open else "Browser: Closed")

    def set_sync_indicator(self, syncing: bool):
        text = "\u2b24  Synced" if syncing else "\u2b24  Not syncing"
        color = Mocha.GREEN if syncing else Mocha.OVERLAY0
        self._sync_var.set(text)
        self._sync_lbl.configure(fg=color)

    def reset(self):
        self._peer_var.set("Waiting for friend\u2026")
        self._peer_lbl.configure(fg=Mocha.YELLOW)
        self._status_var.set("Starting tunnel\u2026")
        self._room_code_var.set("Generating\u2026")
        self.set_browser_status(False)
        self.set_sync_indicator(False)
