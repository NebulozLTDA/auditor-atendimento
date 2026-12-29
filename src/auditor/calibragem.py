"""Transforma notas em veredito. Cada item tem seu corte, ajustado nas ligações de dev.

Modelo pequeno tende a dizer "sim" para tudo: a nota de uma falha clara passa de 0,6. Mas a ordem das notas é boa,
então o corte certo por item separa falha de acerto onde o 0,5 não separa.
"""

import json
from importlib.resources import files

from .itens import ITENS, Parecer

Notas = dict[str, tuple[float, int | None]]  # item (ou "problema") -> nota de 0 a 1 e fala que a gerou


def cortes(metodo: str) -> dict[str, float]:
    return json.loads(files("auditor").joinpath("cortes.json").read_text()).get(metodo, {})


def aplicar(notas: Notas, corte: dict[str, float]) -> dict[str, Parecer]:
    saida = {}
    for item in ITENS:
        nota, fala = notas[item.chave]
        if nota >= corte.get(item.chave, 0.5):
            valor = "sim"
        else:
            valor = "nao"
            fala = None
        if item.chave == "empatia" and notas["problema"][0] < corte.get("problema", 0.5):
            valor, fala = "na", None  # sem problema relatado, não há o que reconhecer
        saida[item.chave] = Parecer(valor, fala, round(nota, 3))
    return saida


def ajustar(exemplos: list[tuple[Notas, dict[str, str]]], minimo: int = 2) -> dict[str, float]:
    """Escolhe por item o corte com melhor média entre acertar os "sim" e acertar os "nao".

    Item com menos de `minimo` exemplos de um dos lados fica com 0,5: ajustar com um exemplo só é decorar.
    """
    saida = {}
    for chave in [*(i.chave for i in ITENS), "problema"]:
        if chave == "problema":
            pares = [(n[chave][0], r["empatia"] != "na") for n, r in exemplos]
        else:
            pares = [(n[chave][0], r[chave] == "sim") for n, r in exemplos if r[chave] != "na"]
        sim, nao = sorted(n for n, v in pares if v), sorted(n for n, v in pares if not v)
        if min(len(sim), len(nao)) < minimo:
            continue
        pontos = sorted({n for n, _ in pares})
        candidatos = [(a + b) / 2 for a, b in zip(pontos, pontos[1:], strict=False)]
        saida[chave] = round(
            max(candidatos, key=lambda c: sum(n >= c for n in sim) / len(sim) + sum(n < c for n in nao) / len(nao)), 4
        )
    return saida
