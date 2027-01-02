"""Do áudio às falas: acha onde há voz e transcreve cada trecho, um canal por pessoa.

Central telefônica grava atendente e cliente em canais separados. Isso dispensa adivinhar quem falou e permite
medir interrupção, que some quando os dois são misturados num canal só.
"""

import os
from bisect import bisect_right
from dataclasses import asdict, dataclass
from itertools import pairwise
from pathlib import Path

import numpy as np
import soundfile as sf

TAXA = 16_000
MODELO = "nemo-parakeet-tdt-0.6b-v3"
JANELA = 25.0  # segundos; mais longa que isso, a transcrição estoura a memória

Intervalo = tuple[float, float]


@dataclass
class Fala:
    inicio: float
    fim: float
    papel: str  # "atendente" ou "cliente"
    texto: str

    def dict(self) -> dict:
        return asdict(self)


def ler_canais(caminho: str | Path) -> np.ndarray:
    """Áudio em 16 kHz, no formato (canais, amostras)."""
    try:
        onda, taxa = sf.read(caminho, dtype="float32", always_2d=True)
    except sf.LibsndfileError:
        raise ValueError("não consegui ler o áudio. Use WAV, FLAC ou OGG") from None
    onda = onda.T
    if taxa != TAXA:
        onda = np.stack([_reamostrar(canal, taxa, TAXA) for canal in onda])
    return onda


def _reamostrar(onda: np.ndarray, de: int, para: int) -> np.ndarray:
    import soxr

    return soxr.resample(onda, de, para).astype(np.float32)


def janelas(trechos: list[Intervalo], maximo: float = JANELA) -> list[list[Intervalo]]:
    """Agrupa trechos vizinhos, com as pausas entre eles, enquanto couberem em `maximo` segundos.

    O modelo escolhe a língua sozinho. Num trecho curto falta contexto, e ele chega a escrever em espanhol o que foi dito
    em inglês.
    """
    grupos: list[list[Intervalo]] = []
    for trecho in trechos:
        if grupos and trecho[1] - grupos[-1][0][0] <= maximo:
            grupos[-1].append(trecho)
        else:
            grupos.append([trecho])
    return grupos


def repartir(trechos: list[Intervalo], pedacos: list[str], instantes: list[float]) -> list[str]:
    """Devolve o texto de cada trecho. A palavra vai para o trecho mais perto do instante em que foi dita.

    `pedacos` são os pedaços de palavra que o modelo escreve; o que abre uma palavra começa com espaço.
    """
    limites = [(antes[1] + depois[0]) / 2 for antes, depois in pairwise(trechos)]
    textos, atual = [""] * len(trechos), 0
    for n, (pedaco, instante) in enumerate(zip(pedacos, instantes, strict=True)):
        if n == 0 or pedaco.startswith(" "):
            atual = bisect_right(limites, instante)
        textos[atual] += pedaco
    return [texto.strip() for texto in textos]


class Transcritor:
    def __init__(self, threads: int | None = None):
        import onnx_asr
        import onnxruntime as rt

        opcoes = rt.SessionOptions()
        opcoes.intra_op_num_threads = threads or int(os.environ.get("AUDITOR_THREADS", 0))
        self.vad = onnx_asr.load_vad("silero")
        self.asr = onnx_asr.load_model(MODELO, quantization="int8", sess_options=opcoes).with_timestamps()

    def voz(self, onda: np.ndarray) -> list[Intervalo]:
        """Intervalos com voz, em segundos. Pausa menor que 0,3 s não separa."""
        trechos = self.vad.segment(onda, sample_rate=TAXA, min_silence_duration_ms=300)
        return [(round(inicio, 2), round(fim, 2)) for inicio, fim in trechos]

    def falas(self, onda: np.ndarray, papel: str) -> list[Fala]:
        """Cada fala é um trecho separado por pausa de 0,6 s ou mais. O modelo ouve uma janela com vários deles."""
        trechos = self.vad.segment(
            onda, sample_rate=TAXA, max_speech_duration_s=JANELA, min_silence_duration_ms=600, speech_pad_ms=200
        )
        saida = []
        # Uma janela por vez: em lote, as curtas são preenchidas até o tamanho da maior, o que gasta tempo e muda o texto
        for grupo in janelas(list(trechos)):
            comeco = grupo[0][0]
            lido = self.asr.recognize(onda[round(comeco * TAXA) : round(grupo[-1][1] * TAXA)], sample_rate=TAXA)
            textos = repartir(grupo, lido.tokens or [], [comeco + t for t in lido.timestamps or []])
            for (inicio, fim), texto in zip(grupo, textos, strict=True):
                if texto:
                    saida.append(Fala(round(inicio, 2), round(fim, 2), papel, texto))
        return saida
