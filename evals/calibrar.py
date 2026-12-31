"""Ajusta os cortes por item nas ligações de dev e grava em src/auditor/cortes.json.

uv run python evals/calibrar.py zeroshot|llm [humana|limpo|telefone]

O padrão é telefone, porque é nele que o sistema trabalha. Corte ajustado em áudio limpo deixa mais itens para revisão.
"""

import json
import sys

import checklist
import dados

from auditor.calibragem import ajustar


def main() -> None:
    metodo, fonte = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "telefone"
    reais = dados.rotulos("dev")
    novos = ajustar([(r["notas"], reais[i]) for i, r in checklist.notas(metodo, "dev", fonte).items()])
    arquivo = dados.RAIZ / "src" / "auditor" / "cortes.json"
    todos = json.loads(arquivo.read_text()) | {metodo: novos}
    arquivo.write_text(json.dumps(todos, indent=1) + "\n")
    print(metodo, novos)


if __name__ == "__main__":
    main()
