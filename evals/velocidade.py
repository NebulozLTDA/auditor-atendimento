"""Cronometra cada etapa da auditoria numa ligação de ajuste, e o Parakeet contra o Whisper em português.

uv run python evals/velocidade.py

Rode com a máquina livre: qualquer outro programa pesado muda o resultado.
"""

import json
import os
import time

import dados
import portugues
import soundfile as sf

from auditor.auditoria import segundo_leitor
from auditor.transcricao import Transcritor


def cronometrar(funcao, *args):
    comeco = time.perf_counter()
    saida = funcao(*args)
    return saida, round(time.perf_counter() - comeco, 1)


def auditoria() -> dict:
    # A ligação de duração mediana do conjunto de ajuste
    ligacoes = sorted(dados.manifesto("dev"), key=lambda m: sf.info(dados.audio(m, "atendente")).duration)
    ligacao = ligacoes[len(ligacoes) // 2]
    canais = {papel: sf.read(dados.audio(ligacao, papel), dtype="float32")[0] for papel in ("atendente", "cliente")}
    transcritor, leitor = Transcritor(), segundo_leitor("llm")
    _, voz = cronometrar(lambda: [transcritor.voz(c) for c in canais.values()])
    falas, texto = cronometrar(lambda: [f.dict() for p, c in canais.items() for f in transcritor.falas(c, p)])
    falas.sort(key=lambda f: f["inicio"])
    _, llm = cronometrar(leitor, falas)
    return {
        "nucleos": os.cpu_count(),
        "ligacao_min": round(len(canais["atendente"]) / 16_000 / 60, 1),
        "segundos": {"detector_de_voz": voz, "transcricao": texto, "llm": llm},
    }


def main() -> None:
    saida = auditoria() | {"portugues_vezes_mais_rapido_que_a_fala": {}}
    frases = portugues.amostra(20)
    segundos = sum(len(onda) for _, _, onda in frases) / 16_000
    for modelo in ("parakeet", "whisper"):
        transcrever = portugues.criar(modelo)
        transcrever(frases[0][2])  # a primeira chamada carrega o modelo
        _, gasto = cronometrar(lambda t=transcrever: [t(onda) for _, _, onda in frases])
        saida["portugues_vezes_mais_rapido_que_a_fala"][modelo] = round(segundos / gasto, 1)
    print(json.dumps(saida, ensure_ascii=False, indent=1))
    (dados.RAIZ / "evals" / "resultados" / "velocidade.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
