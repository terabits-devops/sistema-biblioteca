import json
import threading
import unittest
import urllib.error
import urllib.request

from app import criar_servidor


class TestApp(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor("127.0.0.1", 0)
        cls.base = f"http://127.0.0.1:{cls.servidor.server_address[1]}"
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def _get(self, rota):
        with urllib.request.urlopen(self.base + rota) as resposta:  # nosec B310
            return resposta.status, resposta.read().decode("utf-8")

    def _post(self, rota, dados):
        pedido = urllib.request.Request(
            self.base + rota,
            data=json.dumps(dados).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(pedido) as resposta:  # nosec B310
                return resposta.status
        except urllib.error.HTTPError as erro:
            return erro.code

    def test_health(self):
        status, corpo = self._get("/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(corpo)["status"], "ok")

    def test_lista_livros(self):
        status, corpo = self._get("/livros")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(json.loads(corpo)), 3)

    def test_pagina_inicial(self):
        status, corpo = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("Sistema Biblioteca", corpo)

    def test_cadastrar_livro(self):
        self.assertEqual(self._post("/livros", {"id": 100, "titulo": "Teste"}), 201)
        # mesmo ID de novo deve dar erro
        self.assertEqual(self._post("/livros", {"id": 100, "titulo": "Teste"}), 400)


if __name__ == "__main__":
    unittest.main()
