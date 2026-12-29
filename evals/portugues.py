"""WER em português (FLEURS pt_br) e comparação com o Whisper, com e sem a rede telefônica no caminho.

uv run python evals/portugues.py parakeet|whisper [quantos]

FLEURS é leitura em voz alta de frases de enciclopédia. Serve para saber se o modelo entende português, não para prever
o erro numa ligação brasileira de verdade.
"""

import io
import json
import random
import sys
import tarfile
import time

import dados
import jiwer
import soundfile as sf
from wer import ic95
from whisper_normalizer.basic import BasicTextNormalizer

from auditor.telefone import passar_pelo_telefone


def amostra(quantos: int) -> list[tuple[str, str, object]]:
    raiz = (
        next((dados.RAIZ / "data" / "modelos" / "hub" / "datasets--google--fleurs" / "snapshots").iterdir()) / "data" / "pt_br"
    )
    linhas = [linha.split("\t") for linha in (raiz / "test.tsv").read_text().splitlines()]
    escolhidas = {campos[1]: campos[2] for campos in random.Random(2027).sample(linhas, quantos)}
    saida = []
    with tarfile.open(raiz / "audio" / "test.tar.gz") as pacote:
        for membro in pacote:
            nome = membro.name.rsplit("/", 1)[-1]
            if nome in escolhidas:
                onda, _ = sf.read(io.BytesIO(pacote.extractfile(membro).read()), dtype="float32")
                saida.append((nome, escolhidas[nome], onda))
    return sorted(saida, key=lambda s: s[0])


def criar(modelo: str):
    if modelo == "parakeet":
        from auditor.transcricao import TAXA, Transcritor

        asr = Transcritor().asr
        return lambda onda: " ".join(t.text for t in asr.recognize(onda, sample_rate=TAXA, batch_size=1))
    from faster_whisper import WhisperModel

    whisper = WhisperModel("small", device="cpu", compute_type="int8")
    return lambda onda: " ".join(t.text for t in whisper.transcribe(onda, language="pt", beam_size=5)[0])


def main() -> None:
    modelo, quantos = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 100
    transcrever, normalizar = criar(modelo), BasicTextNormalizer()
    frases = amostra(quantos)
    segundos = sum(len(onda) for _, _, onda in frases) / 16_000
    saida = {"modelo": modelo, "frases": len(frases), "minutos": round(segundos / 60, 1), "condicoes": {}}
    for condicao, passar in (("limpo", lambda onda: onda), ("telefone", passar_pelo_telefone)):
        comeco, pares = time.perf_counter(), []
        for _, real, onda in frases:
            m = jiwer.process_words(normalizar(real), normalizar(transcrever(passar(onda))))
            pares.append((m.substitutions + m.deletions + m.insertions, m.hits + m.substitutions + m.deletions))
        baixo, alto = ic95(pares)
        saida["condicoes"][condicao] = {
            "wer": round(sum(e for e, _ in pares) / sum(n for _, n in pares), 4),
            "ic95": [round(baixo, 4), round(alto, 4)],
            "vezes_mais_rapido_que_a_fala": round(segundos / (time.perf_counter() - comeco), 1),
        }
        print(condicao, saida["condicoes"][condicao], flush=True)
    pasta = dados.RAIZ / "evals" / "resultados"
    pasta.mkdir(exist_ok=True)
    (pasta / f"portugues_{modelo}.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
