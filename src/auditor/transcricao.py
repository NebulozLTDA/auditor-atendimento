"""Do áudio às falas: acha onde há voz e transcreve cada trecho, um canal por pessoa.

Central telefônica grava atendente e cliente em canais separados. Isso dispensa adivinhar quem falou e permite
medir interrupção, que some quando os dois são misturados num canal só.
"""

import os
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

TAXA = 16_000
MODELO = "nemo-parakeet-tdt-0.6b-v3"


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


class Transcritor:
    def __init__(self, threads: int | None = None):
        import onnx_asr
        import onnxruntime as rt

        opcoes = rt.SessionOptions()
        opcoes.intra_op_num_threads = threads or int(os.environ.get("AUDITOR_THREADS", 0))
        self.vad = onnx_asr.load_vad("silero")
        modelo = onnx_asr.load_model(MODELO, quantization="int8", sess_options=opcoes)
        # Trecho de até 25 s: mais curto que isso tira contexto do modelo; mais longo estoura a memória
        self.asr = modelo.with_vad(self.vad, max_speech_duration_s=25, min_silence_duration_ms=600)

    def voz(self, onda: np.ndarray) -> list[tuple[float, float]]:
        """Intervalos com voz, em segundos. Pausa menor que 0,3 s não separa."""
        trechos = self.vad.segment(onda, sample_rate=TAXA, min_silence_duration_ms=300)
        return [(round(inicio, 2), round(fim, 2)) for inicio, fim in trechos]

    def falas(self, onda: np.ndarray, papel: str) -> list[Fala]:
        # Um trecho por vez: em lote, os curtos são preenchidos até o tamanho do maior, o que gasta 1/3 a mais de
        # tempo na CPU e chega a mudar o texto
        trechos = self.asr.recognize(onda, sample_rate=TAXA, batch_size=1)
        return [Fala(round(t.start, 2), round(t.end, 2), papel, t.text.strip()) for t in trechos if t.text.strip()]
