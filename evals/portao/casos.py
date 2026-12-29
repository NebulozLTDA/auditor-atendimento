"""Grava o acerto da regra em cada item de cada ligação de ajuste, no formato do Portão de Qualidade.

uv run --no-project python evals/portao/casos.py casos.jsonl

Só usa a biblioteca padrão, para a verificação rodar em segundos e sem baixar modelo.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "src"))
from auditor.itens import ITENS
from auditor.regras import julgar

RAIZ = Path(__file__).parents[2]


def ler(caminho: str) -> list[dict]:
    return [json.loads(linha) for linha in (RAIZ / caminho).read_text(encoding="utf-8").splitlines()]


def main() -> None:
    rotulos = {r["id"]: r["itens"] for r in ler("evals/rotulos.jsonl")}
    with open(sys.argv[1], "w", encoding="utf-8") as saida:
        for ligacao in ler("evals/portao/falas.jsonl"):
            id_, pareceres = ligacao["id"], julgar(ligacao["falas"])
            for item in ITENS:
                acertou = pareceres[item.chave].valor == rotulos[id_][item.chave][0]
                saida.write(json.dumps({"caso": f"{id_}/{item.chave}", "grupo": id_, "acerto": int(acertou)}) + "\n")


if __name__ == "__main__":
    main()
