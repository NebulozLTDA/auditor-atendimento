"""Ficha da ligação em HTML, um arquivo só. Todo texto vindo da ligação é escapado."""

from html import escape
from textwrap import shorten

from .tempo import unir

_SITUACAO = {
    "nao": ("Falhou", "critico", "✕"),
    "revisar": ("Revisar", "aviso", "?"),
    "sim": ("Cumpriu", "bom", "✓"),
    "na": ("Não se aplica", "neutro", "–"),
}

_CSS = """
:root{color-scheme:light;--plano:#f9f9f9;--sup:#fff;--tinta:#191919;--tinta2:#666;--linha:#e7e7e7;--base:#c2c2c2;
--atendente:#257de0;--cliente:#f47230;--bom:#0aac23;--aviso:#fbb315;--critico:#dc3c3d;--neutro:#c2c2c2;--realce:#eaf2fc}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--plano:#0b0b0b;--sup:#191919;--tinta:#efefef;--tinta2:#9c9c9c;
--linha:#303030;--base:#474747;--atendente:#338ced;--cliente:#e76624;--neutro:#474747;--realce:#1d2b3b}}
*{box-sizing:border-box}
body{margin:0;background:var(--plano);color:var(--tinta);font:16px/1.5 system-ui,sans-serif}
main{max-width:960px;margin:0 auto;padding:32px 16px 64px}
h1{font-size:26px;line-height:1.25;margin:0 0 4px;text-wrap:balance}
h2{font-size:17px;margin:36px 0 12px}
p{margin:0}.leve{color:var(--tinta2)}
.caixa{background:var(--sup);border:1px solid var(--linha);border-radius:10px;padding:16px}
.numeros{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.numeros b{display:block;font-size:28px;line-height:1.2;font-weight:600}
.numeros span{color:var(--tinta2);font-size:14px}
audio{width:100%;margin-top:20px;position:sticky;top:0;z-index:2;background:var(--plano)}
.faixas{padding-left:84px}
.faixa{position:relative;height:26px;border-bottom:1px solid var(--linha)}
.faixa>em{position:absolute;left:-84px;top:3px;font-style:normal;font-size:14px;color:var(--tinta2);display:flex;gap:6px;
align-items:center}.faixa>em i{width:10px;height:10px;border-radius:3px}
.fala{position:absolute;top:4px;height:18px;min-width:2px;border:0;border-radius:3px;padding:0;cursor:pointer}
.fala:hover,.fala:focus-visible{outline:2px solid var(--tinta);outline-offset:1px}
.pausa{position:absolute;top:0;bottom:26px;background:repeating-linear-gradient(45deg,var(--base) 0 1px,transparent 1px 6px);
border-inline:1px solid var(--base)}
.regua{position:relative;height:18px;font-size:12px;color:var(--tinta2);font-variant-numeric:tabular-nums}
.regua span{position:absolute;transform:translateX(-50%)}.regua span:first-child{transform:none}
.nota{margin-top:10px;font-size:14px;color:var(--tinta2)}
#dica{position:fixed;z-index:9;max-width:320px;padding:8px 10px;border-radius:8px;background:var(--tinta);color:var(--sup);
font-size:14px;pointer-events:none}
.itens{list-style:none;margin:0}
.itens li{display:grid;grid-template-columns:132px 1fr;gap:4px 16px;padding:12px 0;border-top:1px solid var(--linha)}
.itens li:first-child{border-top:0;padding-top:0}.itens li:last-child{padding-bottom:0}
.selo{display:flex;gap:8px;align-items:center;align-self:start;height:24px;font-size:14px;white-space:nowrap}
.selo i{width:20px;height:20px;border-radius:50%;display:grid;place-items:center;font:700 12px/1 system-ui;color:#fff}
.selo .aviso{color:#0b0b0b}.selo .neutro{color:var(--tinta)}
.prova{display:block;width:100%;margin-top:4px;padding:0;border:0;background:none;color:var(--tinta2);font:inherit;
font-size:15px;text-align:left;cursor:pointer}.prova:hover{color:var(--tinta);text-decoration:underline}
table{width:100%;border-collapse:collapse;font-size:15px}
td{padding:6px 8px;vertical-align:top;border-top:1px solid var(--linha)}tr:first-child td{border-top:0}
td:first-child{width:56px;color:var(--tinta2);font-variant-numeric:tabular-nums}td:nth-child(2){width:96px}
tr.alvo td{background:var(--realce)}td button{border:0;background:none;color:inherit;font:inherit;padding:0;cursor:pointer}
@media(max-width:560px){.itens li{grid-template-columns:1fr}td:nth-child(2){width:78px}.faixas{padding-left:0}
.faixa{margin-top:20px}.faixa>em{left:0;top:-21px}}
"""

_JS = """
const som=document.querySelector('audio'),dica=document.getElementById('dica');
function ir(n){const l=document.getElementById('f'+n);if(!l)return;
document.querySelectorAll('tr.alvo').forEach(x=>x.classList.remove('alvo'));l.classList.add('alvo');
l.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'});
if(som){som.currentTime=+l.dataset.t;som.play().catch(()=>{})}}
document.addEventListener('click',e=>{const b=e.target.closest('[data-ir]');if(b)ir(b.dataset.ir)});
function mostrar(e){const b=e.target.closest('[data-dica]');if(!b){dica.hidden=true;return}
dica.textContent=b.dataset.dica;dica.hidden=false;const r=b.getBoundingClientRect();
dica.style.left=Math.max(8,Math.min(r.left,innerWidth-dica.offsetWidth-8))+'px';
dica.style.top=(r.top>dica.offsetHeight+12?r.top-dica.offsetHeight-8:r.bottom+8)+'px'}
document.addEventListener('pointermove',mostrar);document.addEventListener('focusin',mostrar);
"""


def _relogio(segundos: float) -> str:
    return f"{int(segundos // 60)}:{int(segundos % 60):02d}"


def _curto(texto: str, limite: int) -> str:
    return escape(shorten(texto, limite, placeholder="…"))


def _plural(n: int, um: str, varios: str) -> str:
    return f"{n} {um if n == 1 else varios}"


def _resumo(itens: dict) -> str:
    conta = {s: sum(i["situacao"] == s for i in itens.values()) for s in _SITUACAO}
    partes = [_plural(conta["nao"], "falha", "falhas") if conta["nao"] else "Nenhuma falha"]
    if conta["revisar"]:
        partes.append(f"{conta['revisar']} para revisar")
    partes.append(_plural(conta["sim"], "item cumprido", "itens cumpridos"))
    return ", ".join(partes[:-1]) + " e " + partes[-1]


def _linha_do_tempo(ficha: dict, duracao: float) -> str:
    def lugar(inicio: float, fim: float) -> str:
        return f"left:{inicio / duracao * 100:.3f}%;width:{(fim - inicio) / duracao * 100:.3f}%"

    faixas = []
    for papel, nome in (("atendente", "Atendente"), ("cliente", "Cliente")):
        blocos = "".join(
            f'<button class="fala" style="{lugar(f["inicio"], f["fim"])};background:var(--{papel})" data-ir="{n}" '
            f'data-dica="{_relogio(f["inicio"])} {nome}: {_curto(f["texto"], 160)}" aria-label="{nome}, {_relogio(f["inicio"])}">'
            "</button>"
            for n, f in enumerate(ficha["falas"])
            if f["papel"] == papel
        )
        faixas.append(f'<div class="faixa"><em><i style="background:var(--{papel})"></i>{nome}</em>{blocos}</div>')
    juntos = unir([tuple(v) for lado in ficha["voz"].values() for v in lado])
    pausas = [(a[1], b[0]) for a, b in zip(juntos, juntos[1:], strict=False) if b[0] - a[1] >= 10]
    marcas = "".join(
        f'<span class="pausa" style="{lugar(*p)}" data-dica="Pausa de {p[1] - p[0]:.0f} s"></span>' for p in pausas
    )
    passo = next((p for p in (30, 60, 120, 300, 600) if duracao / p <= 8), 1800)
    regua = "".join(
        f'<span style="left:{t / duracao * 100:.2f}%">{_relogio(t)}</span>' for t in range(0, int(duracao * 0.97), passo)
    )
    nota = "As áreas riscadas são pausas de 10 s ou mais. " if pausas else ""
    # As pausas ficam numa camada com a mesma margem das faixas
    return (
        f'<div class="faixas"><div style="position:relative;display:grid;gap:8px">{marcas}{"".join(faixas)}'
        f'<div class="regua">{regua}</div></div></div><p class="nota">{nota}Clique numa fala para ir até ela.</p>'
    )


def _checklist(ficha: dict) -> str:
    ordem = list(_SITUACAO)
    linhas = []
    for item in sorted(ficha["itens"].values(), key=lambda i: ordem.index(i["situacao"])):
        rotulo, classe, sinal = _SITUACAO[item["situacao"]]
        prova = ""
        if item["prova"] is not None:
            fala = ficha["falas"][item["prova"]]
            prova = (
                f'<button class="prova" data-ir="{item["prova"]}">{_relogio(fala["inicio"])} '
                f"“{_curto(fala['texto'], 220)}”</button>"
            )
        motivo = f'<p class="leve">{escape(item["motivo"])}</p>' if item["motivo"] else ""
        linhas.append(
            f'<li><span class="selo"><i class="{classe}" style="background:var(--{classe})">{sinal}</i>{rotulo}</span>'
            f"<div><strong>{escape(item['nome'])}</strong>{motivo}{prova}</div></li>"
        )
    return "".join(linhas)


def html(ficha: dict, titulo: str, audio: str | None = None) -> str:
    t = ficha["tempos"]
    duracao, vezes = t["duracao"] or 1.0, t["interrupcoes_atendente"]
    numeros = [
        (f"{t['fala_atendente'] * 100:.0f}%", "da fala é do atendente"),
        (f"{t['silencio'] * 100:.0f}%", "da ligação em silêncio"),
        (f"{t['maior_silencio']:.0f} s", "na maior pausa"),
        (str(vezes), "vez em que o atendente falou por cima" if vezes == 1 else "vezes em que o atendente falou por cima"),
    ]
    falas = "".join(
        f'<tr id="f{n}" data-t="{f["inicio"]}"><td><button data-ir="{n}">{_relogio(f["inicio"])}</button></td>'
        f"<td>{'Atendente' if f['papel'] == 'atendente' else 'Cliente'}</td><td>{escape(f['texto'])}</td></tr>"
        for n, f in enumerate(ficha["falas"])
    )
    return (
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{escape(titulo)}</title><style>{_CSS}</style></head><body><main>"
        f'<h1>{_resumo(ficha["itens"])}</h1><p class="leve">{escape(titulo)}, {_relogio(duracao)} de ligação</p>'
        + (f'<audio controls preload="metadata" src="{escape(audio, quote=True)}"></audio>' if audio else "")
        + f'<h2>Checklist</h2><ul class="itens caixa">{_checklist(ficha)}</ul>'
        + '<h2>Tempos</h2><div class="numeros">'
        + "".join(f'<div class="caixa"><b>{v}</b><span>{r}</span></div>' for v, r in numeros)
        + f'</div><h2>Linha do tempo</h2><div class="caixa">{_linha_do_tempo(ficha, duracao)}</div>'
        f'<h2>Transcrição</h2><div class="caixa"><table>{falas}</table></div>'
        f'</main><div id="dica" role="tooltip" hidden></div><script>{_JS}</script></body></html>'
    )
