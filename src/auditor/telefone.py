"""Simula a rede telefônica: banda de 300 a 3400 Hz, 8 kHz e compressão mu-law (G.711)."""

import numpy as np
import soxr

from .transcricao import TAXA

_MU = 255


def _banda(onda: np.ndarray, taxa: int, baixo: float = 300, alto: float = 3400) -> np.ndarray:
    espectro = np.fft.rfft(onda)
    freq = np.fft.rfftfreq(len(onda), 1 / taxa)
    espectro[(freq < baixo) | (freq > alto)] = 0
    return np.fft.irfft(espectro, len(onda))


def passar_pelo_telefone(onda: np.ndarray) -> np.ndarray:
    """Recebe e devolve 16 kHz; no caminho, perde o que uma ligação de verdade perde."""
    estreita = np.clip(_banda(soxr.resample(onda, TAXA, 8000), 8000), -1, 1)
    comprimida = np.sign(estreita) * np.log1p(_MU * np.abs(estreita)) / np.log1p(_MU)
    nivel = np.round((comprimida + 1) / 2 * _MU)
    comprimida = nivel / _MU * 2 - 1
    volta = np.sign(comprimida) * ((1 + _MU) ** np.abs(comprimida) - 1) / _MU
    return soxr.resample(volta, 8000, TAXA)[: len(onda)].astype(np.float32)
