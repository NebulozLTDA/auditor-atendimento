"""Lê o conjunto de avaliação: ligações, falas transcritas por gente, áudio e rótulos."""

import json
from functools import cache
from pathlib import Path

RAIZ = Path(__file__).parent.parent
AUDIO = RAIZ / "data" / "apptek"
# `confirma_entendimento` foi rotulado e descartado antes de testar os métodos: 78 de 84 deram "sim" e o acordo além do
# acaso entre os dois rotuladores foi zero
ITENS = (
    "empresa", "nome", "oferece_ajuda", "identifica_cliente", "empatia",
    "proximo_passo", "mais_ajuda", "despedida",
)  # fmt: skip


def manifesto(parte: str | None = None) -> list[dict]:
    linhas = json.loads((RAIZ / "evals" / "manifesto.json").read_text())
    return [m for m in linhas if parte in (None, m["parte"])]


@cache
def _falas() -> dict[str, list[dict]]:
    escolhidas = {m["id"] for m in manifesto()}
    saida = {}
    for arquivo in AUDIO.glob("falas_*.jsonl"):
        for linha in arquivo.read_text().splitlines():
            ligacao = json.loads(linha)
            id_ = Path(ligacao["file_name"]).stem
            if id_ in escolhidas:
                saida[id_] = [
                    {
                        "inicio": s["start"],
                        "fim": s["end"],
                        "papel": "atendente" if s["role"] == "agent" else "cliente",
                        "texto": s["text"],
                    }
                    for s in sorted(ligacao["segments"], key=lambda s: s["start"])
                ]
    return saida


def falas(id_: str) -> list[dict]:
    """Falas transcritas por gente, em ordem de início."""
    return _falas()[id_]


def audio(ligacao: dict, papel: str) -> Path:
    return AUDIO / "audio" / f"{ligacao['id']}_channel{ligacao['canais'][papel]}.wav"


def rotulos(parte: str) -> dict[str, dict[str, str]]:
    linhas = [json.loads(linha) for linha in (RAIZ / "evals" / "rotulos.jsonl").read_text().splitlines()]
    return {r["id"]: {i: r["itens"][i][0] for i in ITENS} for r in linhas if r["parte"] == parte}


def transcricao(id_: str, condicao: str) -> dict:
    """Saída do transcritor para uma ligação. Condição: `limpo` ou `telefone`."""
    return json.loads((RAIZ / "data" / "transcricoes" / condicao / f"{id_}.json").read_text())
