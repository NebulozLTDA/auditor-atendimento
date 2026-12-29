"""Mede a triagem com dois leitores: onde concordam o veredito é automático, onde discordam vai para uma pessoa.

uv run python evals/triagem.py zeroshot|llm dev|teste [humana|limpo|telefone]
"""

import json
import sys

import checklist
import dados
from wer import ic95

from auditor.auditoria import decidir
from auditor.itens import ITENS


def medir(segundo: str, parte: str, fonte: str) -> dict:
    a, b, reais = checklist.rodar("regra", parte, fonte), checklist.rodar(segundo, parte, fonte), dados.rotulos(parte)
    por_ligacao = {i: [(reais[i][k.chave], decidir(a[i][k.chave], b[i][k.chave]).situacao) for k in ITENS] for i in a}
    casos = [c for lista in por_ligacao.values() for c in lista]
    automaticos = [(r, s) for r, s in casos if s != "revisar"]
    falhas = [s for r, s in casos if r == "nao"]
    apontadas = [r for r, s in automaticos if s == "nao"]
    return {
        "casos": len(casos),
        "automatico": round(len(automaticos) / len(casos), 3),
        "acerto_do_automatico": round(sum(r == s for r, s in automaticos) / len(automaticos), 3),
        "acerto_ic95": [
            round(v, 3)
            for v in ic95([(sum(r == s for r, s in c), sum(s != "revisar" for _, s in c)) for c in por_ligacao.values()])
        ],
        "falhas": len(falhas),
        "falhas_apontadas": falhas.count("nao"),
        "falhas_para_revisao": falhas.count("revisar"),
        "falhas_perdidas": len(falhas) - falhas.count("nao") - falhas.count("revisar"),
        "alarmes_falsos": sum(r != "nao" for r in apontadas),
    }


def main() -> None:
    segundo, parte = sys.argv[1:3]
    fonte = sys.argv[3] if len(sys.argv) > 3 else "limpo"
    saida = {"segundo": segundo, "parte": parte, "fonte": fonte} | medir(segundo, parte, fonte)
    print(json.dumps(saida, ensure_ascii=False, indent=1))
    pasta = dados.RAIZ / "evals" / "resultados"
    pasta.mkdir(exist_ok=True)
    (pasta / f"triagem_{segundo}_{parte}_{fonte}.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
