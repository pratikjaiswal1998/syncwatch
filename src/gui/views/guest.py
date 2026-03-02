import tkinter as tk
from tkinter import messagebox
from typing import Callable

from src.gui.theme import Mocha
from src.gui import widgets
from src.session.room import decode_room_code


class GuestView:
    """Guest join screen — room code input, connection status, browser controls."""

    def __init__(self, parent: tk.Tk, on_join_session: Callable[[str, str, str], None],
                 on_open_browser: Callable, on_reset_browser: Callable,
                 on_end_session: Callable):
        """
        Args:
            on_join_session: Called with (ws_url, auth_token, display_name).
        """
        self._parent = parent
        self._on_join_session = on_join_session
        self._display_name = ""
        self.frame = tk.Frame(parent, bg=Mocha.BASE)
        self._on_open_browser = on_open_browser
        self._on_reset_browser = on_reset_browser
        self._on_end_session = on_end_session
        self._build()

    def _build(self):
        v = self.frame

        tk.Label(v, text="Join Session", font=("Segoe UI", 18, "bold"),
                 bg=Mocha.BASE, fg=Mocha.MAUVE).pack(pady=(30, 4))
        tk.Label(v, text="Paste the room code from your friend",
                 font=("Segoe UI", 10), bg=Mocha.BASE, fg=Mocha.SUBTEXT0).pack(pady=(0, 16))

        self._code_var = tk.StringVar()
        wrap, _ = widgets.entry(v, textvariable=self._code_var, font_size=8, mono=True)
        wrap.pack(fill="x", padx=40, pady=(0, 10))

        widgets.button(v, "Join Session", self._handle_join, accent=True, width=20).pack(pady=(0, 10))

        self._status_var = tk.StringVar(value="")
        self._status_lbl = tk.Label(v, textvariable=self._status_var,
                                     font=("Segoe UI", 10), bg=Mocha.BASE, fg=Mocha.YELLOW)
        self._status_lbl.pack(pady=(0, 12))

        self._ctrl_frame = tk.Frame(v, bg=Mocha.BASE)
        bf = tk.Frame(self._ctrl_frame, bg=Mocha.BASE)
        bf.pack()
        widgets.button(bf, "Open Browser", self._on_open_browser, accent=True, width=14).pack(side="left", padx=4)
        widgets.button(bf, "Reset Browser", self._on_reset_browser, width=14).pack(side="left", padx=4)

        self._browser_var = tk.StringVar(value="Browser: Closed")
        tk.Label(self._ctrl_frame, textvariable=self._browser_var,
                 font=("Segoe UI", 9), bg=Mocha.BASE, fg=Mocha.OVERLAY0).pack(pady=(6, 0))

        self._sync_var = tk.StringVar(value="")
        self._sync_lbl = tk.Label(self._ctrl_frame, textvariable=self._sync_var,
                                   font=("Segoe UI", 9), bg=Mocha.BASE, fg=Mocha.OVERLAY0)
        self._sync_lbl.pack(pady=4)

        widgets.divider(v)
        widgets.button(v, "Leave Session", self._on_end_session, width=20).pack()

    def set_display_name(self, name: str):
        self._display_name = name

    def _handle_join(self):
        code = self._code_var.get().strip()
        if not code:
            messagebox.showwarning("Room Code", "Please enter the room code.",
                                   parent=self._parent)
            return
        try:
            ws_url, auth_token = decode_room_code(code)
        except Exception:
            messagebox.showerror("Invalid Code", "The room code is invalid.",
                                 parent=self._parent)
            return

        self._status_var.set("Connecting\u2026")
        self._status_lbl.configure(fg=Mocha.YELLOW)
        self._on_join_session(ws_url, auth_token, self._display_name)

    def set_connected(self, host_name: str):
        self._status_var.set(f"\u2713  Connected to {host_name}!")
        self._status_lbl.configure(fg=Mocha.GREEN)
        self._ctrl_frame.pack(pady=4)

    def set_disconnected(self):
        self._status_var.set("\u26a0  Disconnected from host")
        self._status_lbl.configure(fg=Mocha.RED)

    def set_auth_fail(self):
        self._status_var.set("\u2717  Invalid room code")
        self._status_lbl.configure(fg=Mocha.RED)

    def set_browser_status(self, is_open: bool):
        self._browser_var.set("Browser: Open" if is_open else "Browser: Closed")

    def set_sync_indicator(self, syncing: bool):
        text = "\u2b24  Synced" if syncing else "\u2b24  Not syncing"
        color = Mocha.GREEN if syncing else Mocha.OVERLAY0
        self._sync_var.set(text)
        self._sync_lbl.configure(fg=color)

    def reset(self):
        self._status_var.set("")
        self._ctrl_frame.pack_forget()
        self.set_browser_status(False)
        self.set_sync_indicator(False)
