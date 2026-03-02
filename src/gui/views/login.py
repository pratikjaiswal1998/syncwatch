import re
import tkinter as tk
from tkinter import messagebox
import webbrowser
from typing import Callable, Optional

from src.gui.theme import Mocha
from src.gui import widgets
from src.config.settings import load_settings, save_settings


class LoginView:
    """Login screen — display name entry, host/join buttons, ngrok token."""

    def __init__(self, parent: tk.Tk, on_host: Callable[[str, str], None],
                 on_join: Callable[[str], None]):
        """
        Args:
            parent: Root tkinter window.
            on_host: Called with (display_name, ngrok_token) when user clicks Host.
            on_join: Called with (display_name) when user clicks Join.
        """
        self._parent = parent
        self._on_host = on_host
        self._on_join = on_join
        self._settings = load_settings()

        self.frame = tk.Frame(parent, bg=Mocha.BASE)
        self._build()

    def _build(self):
        v = self.frame

        tk.Label(v, text="SyncWatch", font=("Segoe UI", 28, "bold"),
                 bg=Mocha.BASE, fg=Mocha.MAUVE).pack(pady=(30, 4))
        tk.Label(v, text="Watch together. Always in sync.",
                 font=("Segoe UI", 10), bg=Mocha.BASE, fg=Mocha.SUBTEXT0).pack(pady=(0, 28))

        tk.Label(v, text="Your display name", font=("Segoe UI", 9),
                 bg=Mocha.BASE, fg=Mocha.SUBTEXT1).pack(anchor="w", padx=40)
        self._name_var = tk.StringVar()
        wrap, name_entry = widgets.entry(v, textvariable=self._name_var)
        wrap.pack(fill="x", padx=40, pady=(4, 18))
        name_entry.bind("<Return>", lambda _: self._handle_host())

        widgets.button(v, "  Host a Session", self._handle_host, accent=True, width=22).pack(pady=(0, 8))
        widgets.button(v, "  Join a Session", self._handle_join, width=22).pack()

        widgets.divider(v)

        tk.Label(v, text="ngrok auth token  (saved after first use)",
                 font=("Segoe UI", 9), bg=Mocha.BASE, fg=Mocha.OVERLAY0).pack()
        self._ngrok_var = tk.StringVar(value=self._settings.get("ngrok_token", ""))
        wrap2, _ = widgets.entry(v, textvariable=self._ngrok_var, show="\u2022")
        wrap2.pack(fill="x", padx=40, pady=(4, 2))
        tk.Label(v, text="Leave blank to open ngrok.com and get a free token",
                 font=("Segoe UI", 8), bg=Mocha.BASE, fg=Mocha.OVERLAY0).pack()

    def _validate_name(self) -> Optional[str]:
        name = self._name_var.get().strip()
        if not name:
            messagebox.showwarning("Display Name", "Please enter your display name.",
                                   parent=self._parent)
            return None
        if len(name) > 32:
            messagebox.showwarning("Display Name", "Name must be 32 characters or fewer.",
                                   parent=self._parent)
            return None
        if not re.match(r'^[\w\s\-\.]+$', name):
            messagebox.showwarning("Display Name", "Name can only contain letters, numbers, spaces, hyphens, and dots.",
                                   parent=self._parent)
            return None
        return name

    def _handle_host(self):
        name = self._validate_name()
        if not name:
            return
        token = self._ngrok_var.get().strip()
        if not token:
            webbrowser.open("https://dashboard.ngrok.com/get-started/your-authtoken")
            messagebox.showinfo("ngrok Token",
                "Your browser has opened the ngrok dashboard.\n"
                "Copy your auth token, paste it in the field below, then click Host again.",
                parent=self._parent)
            return
        self._settings["ngrok_token"] = token
        save_settings(self._settings)
        self._on_host(name, token)

    def _handle_join(self):
        name = self._validate_name()
        if not name:
            return
        self._on_join(name)
