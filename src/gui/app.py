import tkinter as tk
from tkinter import messagebox
import logging

from src.gui.theme import Mocha
from src.gui.async_support import AsyncRunner
from src.gui.session_manager import SessionManager
from src.gui.views.login import LoginView
from src.gui.views.host import HostView
from src.gui.views.guest import GuestView

logger = logging.getLogger(__name__)


class SyncWatchApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("SyncWatch")
        self.root.geometry("440x560")
        self.root.resizable(False, False)
        self.root.configure(bg=Mocha.BASE)

        self._async = AsyncRunner()
        self._session = SessionManager(self._async)
        self._setup_session_callbacks()

        self._views: dict[str, tk.Frame] = {}
        self._current_view: str | None = None
        self._build_views()
        self._show_view("login")

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_session_callbacks(self):
        ui = self.root.after

        def on_ui(fn, *args):
            self.root.after(0, fn, *args)

        self._session.on_host_status = lambda t: on_ui(self._host_view.set_status, t)
        self._session.on_room_code = lambda c: on_ui(self._host_view.set_room_code, c)
        self._session.on_host_error = lambda e: on_ui(self._on_host_error, e)
        self._session.on_peer_connected = lambda n: on_ui(self._host_view.set_peer_connected, n)
        self._session.on_peer_disconnected = lambda n: on_ui(self._host_view.set_peer_disconnected, n)
        self._session.on_guest_connected = lambda n: on_ui(self._guest_view.set_connected, n)
        self._session.on_guest_disconnected = lambda: on_ui(self._guest_view.set_disconnected)
        self._session.on_guest_auth_fail = lambda: on_ui(self._guest_view.set_auth_fail)
        self._session.on_remote_state = lambda s: on_ui(self._on_remote_state, s)
        self._session.on_browser_closed = lambda: on_ui(self._on_browser_closed)
        self._session.setup_browser_callbacks()

    def _build_views(self):
        self._login_view = LoginView(self.root, self._on_host, self._on_join)
        self._host_view = HostView(self.root, self._open_browser,
                                    self._reset_browser, self._end_session)
        self._guest_view = GuestView(self.root, self._on_join_session,
                                      self._open_browser, self._reset_browser,
                                      self._end_session)
        self._views = {
            "login": self._login_view.frame,
            "host": self._host_view.frame,
            "guest": self._guest_view.frame,
        }

    def _show_view(self, name: str):
        if self._current_view and self._current_view in self._views:
            self._views[self._current_view].pack_forget()
        self._views[name].pack(fill="both", expand=True)
        self._current_view = name

    # -- Login callbacks --

    def _on_host(self, display_name: str, ngrok_token: str):
        self._show_view("host")
        self._session.start_host(ngrok_token)

    def _on_join(self, display_name: str):
        self._guest_view.set_display_name(display_name)
        self._show_view("guest")

    # -- Guest callback --

    def _on_join_session(self, ws_url: str, auth_token: str, display_name: str):
        self._session.join_guest(ws_url, auth_token, display_name)

    # -- Browser controls --

    def _open_browser(self):
        fut = self._session.open_browser()

        def _on_done(f):
            exc = f.exception()
            if exc:
                self.root.after(0, lambda: messagebox.showerror(
                    "Browser Error", str(exc), parent=self.root))
            else:
                self.root.after(0, self._set_browser_status, True)

        fut.add_done_callback(_on_done)

    def _reset_browser(self):
        self._session.reset_browser()
        self._set_browser_status(True)

    def _set_browser_status(self, is_open: bool):
        self._host_view.set_browser_status(is_open)
        self._guest_view.set_browser_status(is_open)

    def _on_browser_closed(self):
        self._set_browser_status(False)

    def _on_remote_state(self, state):
        self._host_view.set_sync_indicator(True)
        self._guest_view.set_sync_indicator(True)

    def _on_host_error(self, error: str):
        self._host_view.set_status("Failed to start session")
        self._host_view.set_room_code(error)
        messagebox.showerror("Session Error",
                             f"Could not start hosting session:\n\n{error}",
                             parent=self.root)

    # -- Session lifecycle --

    def _end_session(self):
        self._session.end_session()
        self._host_view.reset()
        self._guest_view.reset()
        self._show_view("login")

    def _on_close(self):
        self._session.end_session()
        self._async.stop()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
