"""Checklist por classificação zero-shot: pergunta a um modelo de inferência textual se a fala implica a hipótese.

O modelo é multilíngue. A hipótese fica em inglês mesmo que a fala esteja em outra língua.
"""

import os

import numpy as np

from .calibragem import Notas, aplicar, cortes
from .itens import ITENS, PROBLEMA_HIPOTESE, Parecer, janela, limpar

REPO = "Xenova/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"


class ZeroShot:
    def __init__(self, threads: int | None = None):
        import onnxruntime as rt
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        opcoes = rt.SessionOptions()
        opcoes.intra_op_num_threads = threads or int(os.environ.get("AUDITOR_THREADS", 0))
        self._sessao = rt.InferenceSession(
            hf_hub_download(REPO, "onnx/model_quantized.onnx"), opcoes, providers=["CPUExecutionProvider"]
        )
        self._tokenizer = Tokenizer.from_file(hf_hub_download(REPO, "tokenizer.json"))
        self._tokenizer.enable_truncation(256)
        self._tokenizer.enable_padding()

    def implica(self, pares: list[tuple[str, str]]) -> np.ndarray:
        """Chance de cada fala implicar a hipótese correspondente."""
        # Lotes de tamanho parecido: preencher frase curta até a mais longa desperdiça conta
        ordem = sorted(range(len(pares)), key=lambda i: len(pares[i][0]))
        notas = np.zeros(len(pares))
        entradas = {e.name for e in self._sessao.get_inputs()}
        for k in range(0, len(ordem), 16):
            lote = ordem[k : k + 16]
            fichas = self._tokenizer.encode_batch([pares[i] for i in lote])
            campos = {
                "input_ids": np.array([f.ids for f in fichas], dtype=np.int64),
                "attention_mask": np.array([f.attention_mask for f in fichas], dtype=np.int64),
                "token_type_ids": np.array([f.type_ids for f in fichas], dtype=np.int64),
            }
            saida = self._sessao.run(None, {n: v for n, v in campos.items() if n in entradas})[0]
            exp = np.exp(saida - saida.max(axis=1, keepdims=True))
            notas[lote] = exp[:, 0] / exp.sum(axis=1)  # 0 = implica, 1 = neutro, 2 = contradiz
        return notas

    def _melhor(self, falas: list[dict], posicoes: list[int], hipotese: str) -> tuple[int | None, float]:
        if not posicoes:
            return None, 0.0
        notas = self.implica([(limpar(falas[i]["texto"]), hipotese) for i in posicoes])
        k = int(notas.argmax())
        return posicoes[k], round(float(notas[k]), 3)

    def notas(self, falas: list[dict]) -> Notas:
        saida: Notas = {}
        for item in ITENS:
            fala, nota = self._melhor(falas, janela(falas, item), item.hipotese)
            saida[item.chave] = (nota, fala)
        do_cliente = [i for i, f in enumerate(falas) if f["papel"] == "cliente" and limpar(f["texto"])]
        fala, nota = self._melhor(falas, do_cliente, PROBLEMA_HIPOTESE)
        saida["problema"] = (nota, fala)
        return saida

    def julgar(self, falas: list[dict]) -> dict[str, Parecer]:
        return aplicar(self.notas(falas), cortes("zeroshot"))
