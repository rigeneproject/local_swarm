import http.client
import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from interfaccia import server  # noqa: E402


class Vista(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = server.Server(("127.0.0.1", 0), server.Gestore)
        threading.Thread(target=cls.s.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown()
        cls.s.server_close()

    def chiedi(self, metodo, via, host=None):
        c = http.client.HTTPConnection("127.0.0.1", self.s.server_port, timeout=15)
        c.request(metodo, via, headers={"Host": host} if host else {})
        r = c.getresponse()
        d = r.read()
        c.close()
        return r.status, d

    def test_pagina_e_quadro(self):
        self.assertIn(b"Swarm organismo", self.chiedi("GET", "/")[1])
        s, d = self.chiedi("GET", "/api/quadro")
        self.assertEqual(s, 200)
        self.assertIn("pc", json.loads(d))

    def test_cpu_da_thread_diversi(self):
        fine = time.monotonic() + 0.8
        while time.monotonic() < fine:
            pass
        self.assertGreater(json.loads(self.chiedi("GET", "/api/quadro")[1])["pc"]["cpu_pct"], 0)

    def test_sola_lettura_e_solo_da_qui(self):
        self.assertEqual(self.chiedi("GET", "/", "sito.esempio")[0], 403)
        self.assertEqual(self.chiedi("POST", "/api/quadro")[0], 501)
        for v in ("/../genoma/genoma.json", "/genoma/genoma.json", "/%2e%2e/avvia.py"):
            self.assertEqual(self.chiedi("GET", v)[0], 404)
        self.assertEqual(self.s.server_address[0], "127.0.0.1")

    def test_quadro_senza_file(self):
        with tempfile.TemporaryDirectory() as d:
            q = server.quadro(Path(d))
        self.assertEqual((q["lotti"], q["eventi"], q["memoria"]["episodi"]), ([], [], 0))


if __name__ == "__main__":
    unittest.main()
