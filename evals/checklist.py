"""Mede o checklist contra os rótulos. O que importa é achar a falha: positivo aqui é o "nao".

uv run python evals/checklist.py regra|zeroshot|llm dev|teste [humana|limpo|telefone]
"""

import json
import sys
import time
from collections import Counter

import dados
from wer import ic95

from auditor import regras
from auditor.calibragem import aplicar, cortes
from auditor.itens import ITENS, Parecer


def falas(id_: str, fonte: str) -> list[dict]:
    return dados.falas(id_) if fonte == "humana" else dados.transcricao(id_, fonte)["falas"]


def criar(metodo: str):
    if metodo == "zeroshot":
        from auditor.zeroshot import ZeroShot

        return ZeroShot()
    from auditor.llm import LLM

    return LLM()


def notas(metodo: str, parte: str, fonte: str) -> dict[str, dict]:
    """Notas cruas do modelo, retomando o que já está em disco: assim dá para recalibrar sem rodar de novo."""
    pasta = dados.RAIZ / "data" / "notas"
    pasta.mkdir(exist_ok=True)
    arquivo = pasta / f"{metodo}_{parte}_{fonte}.jsonl"
    prontas = {r["id"]: r for r in map(json.loads, arquivo.read_text().splitlines())} if arquivo.exists() else {}
    modelo = None
    with arquivo.open("a") as saida:
        for ligacao in dados.manifesto(parte):
            if ligacao["id"] in prontas:
                continue
            modelo = modelo or criar(metodo)
            comeco = time.perf_counter()
            resultado = modelo.notas(falas(ligacao["id"], fonte))
            registro = {"id": ligacao["id"], "segundos": round(time.perf_counter() - comeco, 1), "notas": resultado}
            prontas[ligacao["id"]] = registro
            saida.write(json.dumps(registro) + "\n")
            saida.flush()
    return {ligacao["id"]: prontas[ligacao["id"]] for ligacao in dados.manifesto(parte)}


def rodar(metodo: str, parte: str, fonte: str) -> dict[str, dict[str, Parecer]]:
    if metodo == "regra":
        return {m["id"]: regras.julgar(falas(m["id"], fonte)) for m in dados.manifesto(parte)}
    return {i: aplicar(r["notas"], cortes(metodo)) for i, r in notas(metodo, parte, fonte).items()}


def contar(pares: list[tuple[str, str]]) -> dict:
    """Pares (real, previsto). Conta falhas achadas, alarmes falsos e acerto geral."""
    achadas = sum(r == p == "nao" for r, p in pares)
    apontadas, existentes = sum(p == "nao" for _, p in pares), sum(r == "nao" for r, _ in pares)
    return {
        "falhas": existentes,
        "apontadas": apontadas,
        "achadas": achadas,
        "precisao": round(achadas / apontadas, 3) if apontadas else None,
        "cobertura": round(achadas / existentes, 3) if existentes else None,
        "acerto": round(sum(r == p for r, p in pares) / len(pares), 3),
    }


def ic_por_ligacao(casos: dict[str, list[tuple[str, str]]]) -> dict:
    """IC 95% sorteando ligações inteiras, porque os itens de uma mesma ligação não são independentes."""
    achadas = {i: sum(r == p == "nao" for r, p in c) for i, c in casos.items()}
    saida = {}
    for nome, lado in (("precisao", 1), ("cobertura", 0)):
        pares = [(achadas[i], sum(c[lado] == "nao" for c in casos[i])) for i in casos]
        saida[nome] = [round(v, 3) for v in ic95(pares)]
    return saida


def avaliar(previstos: dict[str, dict[str, Parecer]], parte: str) -> dict:
    reais = dados.rotulos(parte)
    pares = {i.chave: [(reais[id_][i.chave], p[i.chave].valor) for id_, p in previstos.items()] for i in ITENS}
    return {
        "itens": {k: contar(v) for k, v in pares.items()},
        "total": contar([par for lista in pares.values() for par in lista]),
        "ic95": ic_por_ligacao({i: [(reais[i][k.chave], p[k.chave].valor) for k in ITENS] for i, p in previstos.items()}),
    }


def main() -> None:
    metodo, parte = sys.argv[1:3]
    fonte = sys.argv[3] if len(sys.argv) > 3 else "humana"
    previstos = rodar(metodo, parte, fonte)
    saida = {"metodo": metodo, "parte": parte, "fonte": fonte, "ligacoes": len(previstos), **avaliar(previstos, parte)}
    for nome, r in [*saida["itens"].items(), ("TOTAL", saida["total"])]:
        print(
            f"{nome:20} falhas {r['falhas']:3} apontadas {r['apontadas']:3} achadas {r['achadas']:3} acerto {r['acerto']:.2f}"
        )
    print("precisão", saida["total"]["precisao"], "cobertura", saida["total"]["cobertura"], "IC 95%", saida["ic95"])
    if parte == "dev":  # no teste, olhar caso a caso contaminaria os ajustes seguintes
        reais = dados.rotulos(parte)
        erros = Counter()
        for id_, p in previstos.items():
            for i in ITENS:
                if p[i.chave].valor != reais[id_][i.chave]:
                    erros[i.chave] += 1
                    print(
                        "  erro",
                        id_,
                        i.chave,
                        "real",
                        reais[id_][i.chave],
                        "previsto",
                        p[i.chave].valor,
                        p[i.chave].prova,
                    )
    pasta = dados.RAIZ / "evals" / "resultados"
    pasta.mkdir(exist_ok=True)
    (pasta / f"checklist_{metodo}_{parte}_{fonte}.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
