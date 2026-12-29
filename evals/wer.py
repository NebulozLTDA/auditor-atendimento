"""Taxa de palavras erradas (WER) com a normalização oficial do conjunto AppTek.

uv run python evals/wer.py dev|teste [limpo|telefone]
"""

import ast
import json
import random
import re
import sys
from collections import defaultdict
from functools import cache

import dados
import jiwer
from whisper_normalizer.english import EnglishTextNormalizer


@cache
def _pos() -> jiwer.Compose:
    """Trocas de palavras publicadas com o conjunto. O arquivo é lido como dado, sem executar."""
    trocas: dict[str, str] = {}
    for no in ast.parse((dados.AUDIO / "word_mappings.py").read_text()).body:
        if isinstance(no, ast.Assign) and isinstance(no.value, ast.Dict) and None not in no.value.keys:
            trocas |= ast.literal_eval(no.value)
    return jiwer.Compose(
        [
            jiwer.ToLowerCase(),
            jiwer.RemovePunctuation(),
            jiwer.RemoveMultipleSpaces(),
            jiwer.Strip(),
            jiwer.SubstituteWords(trocas),
            jiwer.RemoveMultipleSpaces(),
            jiwer.Strip(),
        ]
    )


_normalizar = EnglishTextNormalizer()


def limpar(texto: str, previsto: bool) -> str:
    texto = re.sub(r"\boh\b", "", texto, flags=re.I) if previsto else re.sub(r"\b(\w+)~(?=\W|$)", "", texto)
    texto = re.sub(r"\b\d+(?:\s+\d+)+\b", lambda m: m.group(0).replace(" ", ""), _normalizar(texto))
    return _pos()(texto)


def erros(real: str, previsto: str) -> tuple[int, int]:
    """Palavras erradas e palavras da referência."""
    medida = jiwer.process_words(limpar(real, False), limpar(previsto, True))
    return (
        medida.substitutions + medida.deletions + medida.insertions,
        medida.hits + medida.substitutions + medida.deletions,
    )


def ic95(pares: list[tuple[int, int]], voltas: int = 2000) -> tuple[float, float]:
    """Intervalo de 95% sorteando ligações inteiras: palavras da mesma ligação não são independentes."""
    sorteio = random.Random(0)
    taxas = []
    for _ in range(voltas):
        amostra = sorteio.choices(pares, k=len(pares))
        taxas.append(sum(e for e, _ in amostra) / sum(n for _, n in amostra))
    taxas.sort()
    return taxas[int(voltas * 0.025)], taxas[int(voltas * 0.975)]


def main() -> None:
    parte, condicao = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "limpo"
    por_ligacao, grupos = [], defaultdict(list)
    for ligacao in dados.manifesto(parte):
        saida = dados.transcricao(ligacao["id"], condicao)
        soma = [0, 0]
        for papel in ("atendente", "cliente"):
            real = " ".join(f["texto"] for f in dados.falas(ligacao["id"]) if f["papel"] == papel)
            previsto = " ".join(f["texto"] for f in saida["falas"] if f["papel"] == papel)
            e, n = erros(real, previsto)
            soma[0] += e
            soma[1] += n
        por_ligacao.append(tuple(soma))
        grupos[ligacao["sotaque"]].append(tuple(soma))

    def taxa(pares):
        return round(sum(e for e, _ in pares) / sum(n for _, n in pares), 4)

    baixo, alto = ic95(por_ligacao)
    resumo = {
        "parte": parte,
        "condicao": condicao,
        "ligacoes": len(por_ligacao),
        "palavras": sum(n for _, n in por_ligacao),
        "wer": taxa(por_ligacao),
        "ic95": [round(baixo, 4), round(alto, 4)],
        "por_sotaque": dict(sorted(((s, taxa(p)) for s, p in grupos.items()), key=lambda x: x[1])),
    }
    print(json.dumps(resumo, ensure_ascii=False, indent=1))
    pasta = dados.RAIZ / "evals" / "resultados"
    pasta.mkdir(exist_ok=True)
    (pasta / f"wer_{parte}_{condicao}.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
