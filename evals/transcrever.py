"""Transcreve a amostra e guarda falas e intervalos de voz. Retoma de onde parou.

uv run python evals/transcrever.py limpo            # áudio original, 16 kHz
uv run python evals/transcrever.py telefone teste   # o mesmo áudio como se viesse da rede telefônica
"""

import json
import sys
import time

import dados

from auditor.telefone import passar_pelo_telefone
from auditor.transcricao import Transcritor, ler_canais


def main() -> None:
    condicao, parte = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
    fatia, de = (int(n) for n in (sys.argv[3] if len(sys.argv) > 3 else "0/1").split("/"))
    pasta = dados.RAIZ / "data" / "transcricoes" / condicao
    pasta.mkdir(parents=True, exist_ok=True)
    transcritor = Transcritor()
    for ligacao in dados.manifesto(parte)[fatia::de]:
        destino = pasta / f"{ligacao['id']}.json"
        if destino.exists():
            continue
        saida = {"falas": [], "voz": {}, "segundos": 0.0}
        for papel in ("atendente", "cliente"):
            onda = ler_canais(dados.audio(ligacao, papel))[0]
            if condicao == "telefone":
                onda = passar_pelo_telefone(onda)
            comeco = time.perf_counter()
            saida["voz"][papel] = transcritor.voz(onda)
            saida["falas"] += [f.dict() for f in transcritor.falas(onda, papel)]
            saida["segundos"] += time.perf_counter() - comeco
        saida["falas"].sort(key=lambda f: f["inicio"])
        saida["segundos"] = round(saida["segundos"], 1)
        destino.write_text(json.dumps(saida, ensure_ascii=False))
        print(ligacao["id"], saida["segundos"], flush=True)


if __name__ == "__main__":
    main()
