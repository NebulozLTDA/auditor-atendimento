"""Compara os tempos medidos pelo detector de voz com os tempos marcados por gente.

uv run python evals/tempos.py dev|teste [limpo|telefone]
"""

import json
import statistics
import sys

import dados

from auditor.tempo import medir

CAMPOS = ("fala_atendente", "silencio", "maior_silencio", "silencios_longos", "interrupcoes_atendente")


def main() -> None:
    parte, condicao = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "limpo"
    pares = []
    for ligacao in dados.manifesto(parte):
        gente = {
            papel: [(f["inicio"], f["fim"]) for f in dados.falas(ligacao["id"]) if f["papel"] == papel]
            for papel in ("atendente", "cliente")
        }
        maquina = dados.transcricao(ligacao["id"], condicao)["voz"]
        # A marcação humana deixa folga nas bordas das falas, então exige sobreposição maior para contar interrupção
        pares.append((medir(gente, ligacao["duracao"], 1.0), medir(maquina, ligacao["duracao"])))
    saida = {"parte": parte, "condicao": condicao, "ligacoes": len(pares), "campos": {}}
    for campo in CAMPOS:
        real = [getattr(g, campo) for g, _ in pares]
        medido = [getattr(m, campo) for _, m in pares]
        erros = [abs(r - m) for r, m in zip(real, medido, strict=True)]
        saida["campos"][campo] = {
            "mediana_real": round(statistics.median(real), 3),
            "mediana_medida": round(statistics.median(medido), 3),
            "erro_medio": round(statistics.mean(erros), 3),
            "correlacao": round(statistics.correlation(real, medido), 2),
        }
        print(campo, saida["campos"][campo])
    pasta = dados.RAIZ / "evals" / "resultados"
    pasta.mkdir(exist_ok=True)
    (pasta / f"tempos_{parte}_{condicao}.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
