"""API: recebe a gravação, devolve um número de protocolo e audita em segundo plano.

Uma ligação de 10 minutos leva mais de um minuto de CPU, tempo demais para segurar a conexão aberta.
"""

import json
import logging
import os
import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse

from .relatorio import html

LIMITE = 200 * 1024 * 1024  # cerca de 50 min em 2 canais de 16 kHz


class Fila:
    """Audita uma ligação por vez. O estado fica em disco para sobreviver a uma reinicialização."""

    def __init__(self, pasta: Path, auditor):
        self.pasta = pasta
        self.pasta.mkdir(parents=True, exist_ok=True)
        self._auditor = auditor
        self._fila = ThreadPoolExecutor(1)
        for arquivo in self.pasta.glob("*.json"):
            dados = json.loads(arquivo.read_text())
            if dados["situacao"] == "na fila":
                self._fila.submit(self._auditar, dados["id"], dados["canal_atendente"])

    def _gravar(self, dados: dict) -> None:
        destino = self.pasta / f"{dados['id']}.json"
        parcial = destino.with_suffix(".parcial")
        parcial.write_text(json.dumps(dados, ensure_ascii=False))
        parcial.rename(destino)  # quem lê nunca vê arquivo pela metade

    def ler(self, id_: str) -> dict:
        arquivo = self.pasta / f"{id_}.json"
        if not re.fullmatch(r"[0-9a-f]{32}", id_) or not arquivo.exists():
            raise HTTPException(404, "auditoria não encontrada")
        return json.loads(arquivo.read_text())

    def entrar(self, id_: str, canal_atendente: int) -> dict:
        dados = {"id": id_, "situacao": "na fila", "canal_atendente": canal_atendente}
        self._gravar(dados)
        self._fila.submit(self._auditar, id_, canal_atendente)
        return dados

    def _auditar(self, id_: str, canal_atendente: int) -> None:
        dados = {"id": id_, "canal_atendente": canal_atendente}
        try:
            ficha = self._auditor.auditar(self.pasta / f"{id_}.audio", canal_atendente)
            self._gravar({**dados, "situacao": "pronta", "ficha": ficha})
        except ValueError as erro:  # áudio errado: quem enviou precisa saber por quê
            self._gravar({**dados, "situacao": "erro", "erro": str(erro)})
        except Exception:  # defeito nosso: o detalhe fica no log do servidor, e a fila segue
            logging.exception("auditoria %s falhou", id_)
            self._gravar({**dados, "situacao": "erro", "erro": "falha ao auditar"})

    def fechar(self) -> None:
        self._fila.shutdown(cancel_futures=True)


def criar(auditor=None, pasta: Path | None = None) -> FastAPI:
    @asynccontextmanager
    async def vida(app: FastAPI):
        from .auditoria import Auditor, segundo_leitor

        leitor = auditor or Auditor(segundo=segundo_leitor(os.environ.get("AUDITOR_SEGUNDO", "llm")))
        app.state.fila = Fila(pasta or Path(os.environ.get("AUDITOR_DADOS", "data/auditorias")), leitor)
        yield
        app.state.fila.fechar()

    app = FastAPI(title="Auditor de Atendimento", lifespan=vida)

    @app.get("/saude")
    def saude() -> dict:
        return {"ok": True}

    @app.post("/auditorias", status_code=202)
    async def enviar(pedido: Request, canal_atendente: int = 1) -> dict:
        """O corpo é o próprio arquivo de áudio (WAV, FLAC ou OGG), com dois canais."""
        if canal_atendente not in (1, 2):
            raise HTTPException(422, "canal_atendente deve ser 1 ou 2")
        fila, id_ = pedido.app.state.fila, uuid.uuid4().hex
        destino, recebido = fila.pasta / f"{id_}.audio", 0
        try:
            with destino.open("wb") as saida:
                async for pedaco in pedido.stream():
                    recebido += len(pedaco)
                    if recebido > LIMITE:
                        raise HTTPException(413, "arquivo maior que 200 MB")
                    saida.write(pedaco)
            if not recebido:
                raise HTTPException(422, "envie o áudio no corpo do pedido")
        except BaseException:
            destino.unlink(missing_ok=True)
            raise
        return fila.entrar(id_, canal_atendente)

    @app.get("/auditorias/{id_}")
    def consultar(id_: str, pedido: Request) -> dict:
        return pedido.app.state.fila.ler(id_)

    @app.get("/auditorias/{id_}/relatorio", response_class=HTMLResponse)
    def relatorio(id_: str, pedido: Request) -> str:
        dados = pedido.app.state.fila.ler(id_)
        if dados["situacao"] != "pronta":
            raise HTTPException(409, f"auditoria com situação: {dados['situacao']}")
        return html(dados["ficha"], f"Ligação {id_[:8]}", f"/auditorias/{id_}/audio")

    @app.get("/auditorias/{id_}/audio")
    def audio(id_: str, pedido: Request) -> FileResponse:
        fila = pedido.app.state.fila
        fila.ler(id_)
        return FileResponse(fila.pasta / f"{id_}.audio", media_type="audio/wav")

    return app


app = criar()
