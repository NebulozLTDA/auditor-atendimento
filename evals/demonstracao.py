"""Monta a página de demonstração em `docs/`: uma ligação do teste, auditada a partir do áudio de telefone.

uv run python evals/demonstracao.py         # audita de novo e monta a página
uv run python evals/demonstracao.py pagina  # só remonta a página, com a ficha já gravada
"""

import json
import sys

import dados

from auditor.relatorio import html

LIGACAO = "en_US_General_Retail_1586749"
DOCS = dados.RAIZ / "docs"
CODIGO = "https://github.com/NebulozLTDA/auditor-atendimento"
SITE = "https://nebulozltda.github.io/auditor-atendimento/"
TITULO = "Auditor de Atendimento: ouça uma ligação auditada"
RESUMO = "Ficha montada por modelos abertos, rodando em CPU: checklist com a fala que prova cada item, tempos e transcrição."

_CABECA = f"""<title>{TITULO}</title><meta name="description" content="{RESUMO}">
<meta property="og:title" content="{TITULO}"><meta property="og:description" content="{RESUMO}">
<meta property="og:type" content="website"><meta property="og:url" content="{SITE}">
<meta property="og:image" content="{SITE}capa.png">
<style>a{{color:inherit}}.topo{{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 16px;margin-bottom:20px}}
.guia{{max-width:72ch;margin-bottom:36px}}.guia p,.guia ul{{margin:0 0 12px}}.guia ul{{padding-left:20px}}
footer{{max-width:72ch;margin-top:36px;font-size:14px;color:var(--tinta2)}}footer p{{margin-bottom:8px}}</style>"""

_GUIA = f"""<div class="topo"><strong>Auditor de Atendimento</strong><a href="{CODIGO}">Código e resultados no GitHub</a></div>
<div class="guia"><p>O sistema ouviu esta ligação, em qualidade de telefone, e montou sozinho a ficha abaixo. Uma pessoa liga
para uma loja e compra uma jaqueta. Aperte o play ou clique em qualquer fala.</p>
<ul><li><strong>Falhou:</strong> os dois leitores, uma regra e um LLM, concordam que o atendente não fez.</li>
<li><strong>Revisar:</strong> os leitores discordam, e uma pessoa decide. Nos três casos desta ligação, um deles estava errado:
a regra em um, o LLM em dois.</li></ul>
<p>Nesta ligação, nenhum veredito automático saiu errado. Nos testes, com 111 ligações,
<a href="{CODIGO}#resultados">cerca de um em cada doze estava errado</a>. A transcrição está como o modelo a fez,
com os erros dele.</p>
<p lang="en" class="leve">The call is in English and the report is in Portuguese.
<a href="{CODIGO}/blob/main/README.en.md">Read about the project in English</a>.</p></div>"""

_RODAPE = f"""<footer><p>A ligação é encenada, com nomes fictícios. Foi escolhida entre as de teste por ser curta e não ter
dados de pagamento nem de contato.</p>
<p>Áudio e transcrição derivam do
<a href="https://huggingface.co/datasets/apptek-com/apptek_callcenter_dialogues">AppTek Call-Center Dialogues</a>, de AppTek.ai
(ligação {LIGACAO}), e seguem a mesma licença,
<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.pt-br">CC BY-SA 4.0</a>. Mudanças: qualidade de telefone simulada,
os dois canais misturados em um para ouvir melhor, compressão em MP3 e transcrição automática, com os erros dela.
Os autores não querem os dados usados para treinar modelos.</p></footer>"""


def auditar() -> None:
    import numpy as np
    import soundfile as sf

    from auditor.auditoria import Auditor, segundo_leitor
    from auditor.telefone import passar_pelo_telefone
    from auditor.transcricao import TAXA, ler_canais

    ligacao = next(m for m in dados.manifesto() if m["id"] == LIGACAO)
    ondas = [passar_pelo_telefone(ler_canais(dados.audio(ligacao, papel))[0]) for papel in ("atendente", "cliente")]
    tamanho = max(map(len, ondas))
    canais = np.stack([np.pad(o, (0, tamanho - len(o))) for o in ondas], axis=1)
    entrada = dados.RAIZ / "data" / "demonstracao.wav"
    sf.write(entrada, canais, TAXA)
    ficha = Auditor(segundo=segundo_leitor("llm")).auditar(entrada)
    (DOCS / "ligacao.json").write_text(json.dumps(ficha, ensure_ascii=False, indent=1) + "\n")
    junto = canais.sum(axis=1)
    sf.write(DOCS / "ligacao.mp3", junto / np.abs(junto).max() * 0.9, TAXA, format="MP3", compression_level=0.7)


def pagina(ficha: dict) -> str:
    texto = html(ficha, "Compra de uma jaqueta", "ligacao.mp3")
    for antes, depois in (
        ("<title>Compra de uma jaqueta</title>", ""),
        ("</head>", _CABECA + "</head>"),
        ("<main>", "<main>" + _GUIA),
        ("</main>", _RODAPE + "</main>"),
    ):
        if texto.count(antes) != 1:
            raise RuntimeError(f"a ficha mudou: esperava um {antes!r}")
        texto = texto.replace(antes, depois)
    return texto


def main() -> None:
    if sys.argv[1:] != ["pagina"]:
        auditar()
    (DOCS / "index.html").write_text(pagina(json.loads((DOCS / "ligacao.json").read_text())))


if __name__ == "__main__":
    main()
