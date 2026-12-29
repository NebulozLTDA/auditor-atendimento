"""Linha de comando: `auditor ligacao.wav` gera a ficha em HTML e em JSON."""

import argparse
import json
from pathlib import Path


def main() -> None:
    p = argparse.ArgumentParser(description="Audita uma ligação gravada em dois canais.")
    p.add_argument("audio", type=Path)
    p.add_argument("--atendente", type=int, choices=(1, 2), default=1, help="canal do atendente (padrão: 1)")
    p.add_argument("--segundo", choices=("llm", "nenhum"), default="llm", help="segundo leitor do checklist")
    p.add_argument("--saida", type=Path, help="arquivo HTML (padrão: ao lado do áudio)")
    opcoes = p.parse_args()

    from .auditoria import Auditor, segundo_leitor
    from .relatorio import html

    if not opcoes.audio.is_file():
        p.error(f"não achei {opcoes.audio}")
    try:
        ficha = Auditor(segundo=segundo_leitor(opcoes.segundo)).auditar(opcoes.audio, opcoes.atendente)
    except ValueError as erro:
        p.error(str(erro))
    saida = opcoes.saida or opcoes.audio.with_suffix(".html")
    saida.write_text(html(ficha, opcoes.audio.stem, opcoes.audio.resolve().as_uri()))
    saida.with_suffix(".json").write_text(json.dumps(ficha, ensure_ascii=False, indent=1))
    for item in ficha["itens"].values():
        print(f"{item['situacao']:8} {item['nome']}")
    print(f"Ficha em {saida}")
