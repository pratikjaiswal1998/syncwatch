from pyngrok import ngrok, conf
import logging

logger = logging.getLogger(__name__)


class Tunnel:
    def __init__(self):
        self._tunnel = None
        self.public_url: str = ""

    def configure(self, auth_token: str):
        conf.get_default().auth_token = auth_token

    def open(self, port: int) -> str:
        """Opens an ngrok HTTP tunnel and returns a ws:// URL."""
        self._tunnel = ngrok.connect(port, "http")
        raw: str = self._tunnel.public_url
        # http(s)://xxx.ngrok.io → ws(s)://xxx.ngrok.io
        if raw.startswith("https"):
            self.public_url = "wss" + raw[5:]
        else:
            self.public_url = "ws" + raw[4:]
        logger.info(f"Tunnel open: {self.public_url}")
        return self.public_url

    def close(self):
        if self._tunnel:
            try:
                ngrok.disconnect(self._tunnel.public_url)
            except Exception:
                pass
            self._tunnel = None
            self.public_url = ""
