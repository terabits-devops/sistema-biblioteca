"""Camada web do Sistema Biblioteca.

Permite que o sistema seja publicado pela Plataforma Terabits Deploy:
abre no navegador e responde em /health para o healthcheck.
Reaproveita as classes da pasta biblioteca (os dados ficam em memória).
"""
import html
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from biblioteca import GerenciadorLivros

VERSAO = os.getenv("APP_VERSION", "dev")

livros = GerenciadorLivros()
livros.cadastrar(1, "Dom Casmurro")
livros.cadastrar(2, "O Cortiço")
livros.cadastrar(3, "Vidas Secas")


def livro_para_dict(livro):
    return {"id": livro.id_livro, "titulo": livro.titulo, "disponivel": livro.disponivel}


class Handler(BaseHTTPRequestHandler):

    def _responder(self, status, corpo, tipo):
        dados = corpo.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def _json(self, status, conteudo):
        self._responder(status, json.dumps(conteudo, ensure_ascii=False), "application/json")

    def do_GET(self):
        # Healthcheck usado pelo pipeline e pelo deploy
        if self.path == "/health":
            return self._json(200, {"status": "ok", "versao": VERSAO})

        # Lista de livros em JSON
        if self.path == "/livros":
            return self._json(200, [livro_para_dict(l) for l in livros.listar()])

        # Página inicial para abrir no navegador
        if self.path == "/":
            itens = "".join(
                f"<li>{html.escape(l.titulo)} - {'Disponível' if l.disponivel else 'Emprestado'}</li>"
                for l in livros.listar()
            )
            pagina = (
                "<h1>Sistema Biblioteca</h1>"
                f"<p>Versão: {html.escape(VERSAO)}</p>"
                f"<ul>{itens}</ul>"
            )
            return self._responder(200, pagina, "text/html")

        self._json(404, {"erro": "Rota não encontrada"})

    def do_POST(self):
        # Cadastra um livro: {"id": 4, "titulo": "Memórias Póstumas"}
        if self.path == "/livros":
            tamanho = int(self.headers.get("Content-Length", 0))
            try:
                dados = json.loads(self.rfile.read(tamanho) or b"{}")
                livro = livros.cadastrar(int(dados["id"]), str(dados["titulo"]))
            except (ValueError, KeyError, TypeError) as erro:
                return self._json(400, {"erro": str(erro)})
            return self._json(201, livro_para_dict(livro))

        self._json(404, {"erro": "Rota não encontrada"})


def criar_servidor(host, porta):
    return ThreadingHTTPServer((host, porta), Handler)


if __name__ == "__main__":
    # Dentro do container precisa escutar em todas as interfaces
    host = os.getenv("HOST", "0.0.0.0")  # nosec B104
    porta = int(os.getenv("PORT", "8000"))
    print(f"Sistema Biblioteca rodando na porta {porta}")
    criar_servidor(host, porta).serve_forever()
