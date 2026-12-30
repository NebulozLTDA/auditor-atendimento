import json

import demonstracao


def test_pagina_publicada_esta_em_dia():
    """Se falhar, a ficha mudou: rode `uv run python evals/demonstracao.py pagina`."""
    ficha = json.loads((demonstracao.DOCS / "ligacao.json").read_text())
    assert (demonstracao.DOCS / "index.html").read_text() == demonstracao.pagina(ficha)
