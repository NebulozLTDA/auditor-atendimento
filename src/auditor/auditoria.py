"""Junta tudo: áudio de dois canais entra, ficha da ligação sai."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import regras
from .itens import ITENS, Parecer
from .tempo import medir
from .transcricao import TAXA, Transcritor, ler_canais

Leitor = Callable[[list[dict]], dict[str, Parecer]]

_LIDO = {"sim": "“cumpriu”", "nao": "“falhou”", "na": "“não se aplica”"}


@dataclass(frozen=True)
class Decisao:
    situacao: str  # "sim", "nao", "na" ou "revisar"
    prova: int | None
    motivo: str = ""


def decidir(a: Parecer, b: Parecer | None) -> Decisao:
    """Dois leitores independentes: se concordam, vale; se não, uma pessoa decide."""
    if b is None or a.valor == b.valor:
        return Decisao(a.valor, a.prova)
    quem = a if a.valor == "sim" else b
    return Decisao("revisar", quem.prova, f"Os leitores discordam: a regra leu {_LIDO[a.valor]}; o segundo, {_LIDO[b.valor]}.")


def segundo_leitor(nome: str) -> Leitor | None:
    if nome == "nenhum":
        return None
    if nome != "llm":
        raise ValueError(f"segundo leitor deve ser llm ou nenhum, veio {nome!r}")
    from .llm import LLM

    return LLM().julgar


class Auditor:
    def __init__(self, transcritor: Transcritor | None = None, segundo: Leitor | None = None):
        self._transcritor = transcritor or Transcritor()
        self._segundo = segundo

    def auditar(self, caminho: str | Path, canal_atendente: int = 1) -> dict:
        onda = ler_canais(caminho)
        if len(onda) != 2:
            raise ValueError(f"esperava um arquivo de 2 canais (atendente e cliente), veio com {len(onda)}")
        if canal_atendente not in (1, 2):
            raise ValueError("canal do atendente deve ser 1 ou 2")
        canais = {"atendente": onda[canal_atendente - 1], "cliente": onda[2 - canal_atendente]}
        voz = {papel: self._transcritor.voz(canal) for papel, canal in canais.items()}
        falas = [f.dict() for papel, canal in canais.items() for f in self._transcritor.falas(canal, papel)]
        falas.sort(key=lambda f: f["inicio"])
        return self.montar(falas, voz, onda.shape[1] / TAXA)

    def montar(self, falas: list[dict], voz: dict, duracao: float) -> dict:
        """Parte que não depende do áudio; serve também a quem já tem a transcrição."""
        a = regras.julgar(falas)
        b = self._segundo(falas) if self._segundo else {}
        itens = {}
        for item in ITENS:
            d = decidir(a[item.chave], b.get(item.chave))
            itens[item.chave] = {"nome": item.nome, "situacao": d.situacao, "prova": d.prova, "motivo": d.motivo}
        return {"tempos": medir(voz, duracao).dict(), "itens": itens, "falas": falas, "voz": voz}
