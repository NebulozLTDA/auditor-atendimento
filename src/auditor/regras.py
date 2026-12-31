"""Checklist por expressão regular. Rápido, explicável e só em inglês."""

import re
from itertools import pairwise

from .itens import ITENS, Item, Parecer, janela, limpar

_NAO_E_NOME = (
    r"(?!(?:The|A|An|Your|My|It|Okay|Ok|Yes|Yeah|So|And|In|For|How|What|Good|Hello|Hi|I|We|You|Sorry|Just|Not|Sure)\b)"
)
_NOME = _NAO_E_NOME + r"[A-Z][\w'&-]+"
_CADASTRO = (
    r"(?:full |last |first |sur|account|customer|booking|reservation|reference|policy|phone|mobile|cell|contact|order|"
    r"tracking|membership|member|loyalty|confirmation|invoice|receipt|serial|e-?mail|home|billing|delivery|postal|street|"
    r"service|property|ticket|card|claim|farm|patient|passport|id\b|name\b|address\b|postcode|zip|date of birth|birth)"
)

# A transcrição de telefone perde a maiúscula e troca palavras: "thank you for calling Motel Six" vira "recalling motel
# sick". Aqui a posição na saudação faz o papel da maiúscula, e estas palavras não podem ser nome de empresa. Sigla sai
# soletrada: "I C I C I Bank"
_COMUM = (
    r"(?:a|about|again|all|alright|am|an|and|are|at|back|because|can|concerning|course|day|do|doing|evening|for|from|glad|"
    r"good|great|happy|he|hello|help|here|hey|hi|him|how|i|i'm|if|in|is|it|it's|just|let|ma'am|madam|may|me|morning|my|no|"
    r"now|of|oh|ok|okay|on|our|perfect|please|regarding|regards|right|see|she|sir|so|sorry|speaking|sure|thank|thanks|that|"
    r"that's|the|them|then|there|they|this|to|today|uh|um|us|we|welcome|well|what|when|with|yeah|yes|you|you're|your)\b"
)
_PALAVRA = rf"(?:(?!{_COMUM})[\w'&-]++ ?)"  # o ++ impede que uma palavra longa conte como duas

REGRAS: dict[str, list[str]] = {
    # Maiúscula importa: é o que separa "thank you for calling Ship N Pack" de "thank you for calling today"
    "empresa": [
        rf"(?i:thank(?:s| you) for (?:calling|contacting|reaching out|choosing|phoning|ringing)(?: in)?(?: to| at)?(?: the)?) {_NOME}",
        rf"(?i:welcome to) (?:the )?\w+|(?i:you're through to|reached(?: out to)?|speaking (?:from|with)|calling from|here at)(?: the)? {_NOME}",
        rf"(?i:this is|my name is|i'm|it's) (?:\w+ ){{1,3}}(?i:from|at|with|here at)(?: the)? {_NOME}",
        rf"\b(?:from|at) (?:the )?{_NOME} {_NOME}",
        rf"(?i:this is)(?: the)? {_NOME} (?!(?i:speaking|here|from|at|with|how|and)\b){_NOME}",
        rf"(?i:this is)(?: the)? {_NOME}(?:,? (?i:my name|and you)| of\b)",
        rf"^(?i:(?:good \w+|hello|hi)[,.!]? )?{_NOME}(?: {_NOME})+[,.!]? (?i:how (?:can|may)|this is|\w+ speaking)",
        r"(?i:customer (?:service|support|care)|help ?desk|support line|information line|inquiry line|department)",
        r"(?i:thank you for (?:calling|contacting)(?: the)? \w+ (?:bank|insurance|clinic|hotel|airlines?|travel|energy))",
        rf"(?i)(?:calling|contacting|phoning|ringing)(?: in)?(?: to| at)?(?: the)?(?:,? u[hm],?)? (?:{_PALAVRA}|(?-i:[A-Z] [A-Z] [A-Z]\b))",
        rf"(?i:(?:through|threw|thru|true|fruit) to(?: the)?) {_NOME}",
        rf"(?i:this is)(?: the)? {_NOME}[.,] (?i:my name)",
        rf"(?i)\bthis is (?:an?|the) {_PALAVRA}{{1,4}}[.,] how (?:can|may)\b",
        rf"(?i)(?:^|[.,!?] ){_PALAVRA}{{2,4}}[.,!]? (?:\w+ speaking[.,!]? )?how (?:can|may)\b",
    ],
    "nome": [
        rf"^(?:[^.?!]*[.!?,] )?(?i:this is) {_NOME}[.!]",
        rf"(?i:my name(?:'s| is)) {_NOME}",
        rf"(?i:this is) {_NOME}(?: {_NOME})?,? (?i:speaking|from|here|with|at|calling|and|how)\b",
        rf"\b{_NOME},? (?i:speaking)\b",
        rf"(?i:speaking (?:with|to)) {_NOME}",
        rf"(?i:call(?:ing)?|contact\w*|reach\w*).{{0,40}}[.!] (?i:this is|i'm|i am) {_NOME}\b",
        rf"^(?i:hello|hi|good \w+)[,.!]? (?i:i'm|i am) {_NOME}\b",
    ],
    "oferece_ajuda": [
        r"(?i)how (?:can|may|could|might|do) (?:i|we) (?:\w+ )?(?:help|assist|be of)",
        r"(?i)how (?:i|we) (?:can|may) (?:help|assist)",
        r"(?i)what can (?:i|we) (?:do|help|assist)",
        r"(?i)(?:can|may) i (?:help|assist) you",
        r"(?i)(?:what (?:seems to be|do you need|brings you)|how can i be of)",
    ],
    "identifica_cliente": [
        rf"(?i)(?:can|may|could|would) (?:i|you|we)\b[^.?!]{{0,60}}\b{_CADASTRO}",
        rf"(?i)what(?:'s| is| was|s)? (?:your|the)[^.?!]{{0,20}}\b{_CADASTRO}",
        rf"(?i)(?:give|tell|confirm|verify|provide|get|take|grab|need|have)[^.?!]{{0,25}} your[^.?!]{{0,20}}\b{_CADASTRO}",
        r"(?i)who am i speaking",
    ],
    "empatia": [
        r"(?i)\b(?:so|really|very|terribly|truly|i'm|i am) sorry (?:to hear|about|for (?:the|that|this|your|any)(?! wait| hold| delay in answering))",
        r"(?i)\bsorry (?:to hear|about (?:that|this|the)|that (?:you|this|happened)|you)",
        r"(?i)\bapologi[sz]e(?! for (?:the|keeping|that) (?:wait|hold|you))|\bmy apologies|\bapologies for (?!the wait)",
        r"(?i)\b(?:understand|imagine) (?:how|your|that (?:must|can|it))|\bi (?:completely |totally |fully )?(?:understand|get it)\b(?! you)",
        r"(?i)\bi know (?:what you mean|how (?:frustrating|hard|difficult|you feel))",
        r"(?i)(?:sounds|must be|must have been|that's|is) (?:really |very |so |quite |such a )?"
        r"(?:frustrating|awful|terrible|horrible|stressful|upsetting|a shame|unfortunate|annoying|inconvenient)",
        r"(?i)\boh+,? (?:no|dear)\b(?! (?:worries|problem))|hope (?:everyone|you're|you are|everything)[^.?!]{0,20} (?:is|all|ok)",
    ],
    "proximo_passo": [
        r"(?i)\byou(?:'ll| will| should|'re going to|'re gonna| are going to|'re gon)\b[^.?!]{0,25}\b(?:receive|get|be|have|need|see|pay)\b",
        r"(?i)\b(?:i|we)(?:'ll| will|'m going to|'re going to|'m gonna|'re gonna| shall)\b[^.?!]{0,40}"
        r"\b(?:send|sent|email|text|call|contact|forward|touch|follow|dispatch|process|put you through|transfer|hold|see you|meet|escalate)",
        r"(?i)\b(?:within|in|takes?) (?:about |the next |around )?(?:[\w-]+ ){1,4}(?:hours?|(?:business |working )?days?|minutes?|weeks?)\b",
        r"(?i)\bconfirmation (?:e-?mail|number|text|message|sms)|look(?:ing)? forward to (?:see|meet)",
    ],
    "mais_ajuda": [
        r"(?i)(?<!if there's )(?<!if there is )(?:anything|something|any ?thing) else\b",
        r"(?i)\bany (?:other|further|more|additional) (?:question|quer|concern|assist|help|information|particular)",
        r"(?i)\bany other\b[^.?!]{0,30}\?",
        r"(?i)\bfurther (?:questions?|assistance)\b[^.!]{0,15}\?",
        r"(?i)(?:would|will) that be (?:all|everything)|is that (?:all|everything)\b",
    ],
    "despedida": [
        r"(?i)\b(?:good ?)?bye\b|\bgood ?night\b|\btake care\b|\bcheers\b|\bsee you\b|\bspeak (?:to you )?soon\b",
        r"(?i)\bthank(?:s| you)\b",
        r"(?i)\bhave (?:a|an|yourself)[^.?!]{0,30}(?:day|evening|afternoon|night|weekend|morning|one|trip|time|rest)\b|\benjoy\b",
    ],
}

_PROBLEMA = re.compile(
    r"(?i)\b(?:problem|issue|broken|broke|not working|(?:does|did|is|was|has|have)n't (?:work|arriv|receiv|come|shown|been)|"
    r"never (?:arrived|received|got|came)|wrong|fault|damaged?|lost|stolen|accident|disappoint|frustrat|unhappy|upset|worried|"
    r"complain|complaint|missing|delayed|overcharged|charged (?:me|twice)|scam|fraud|leak|outage|cutting out|unacceptable|"
    r"ridiculous|terrible|horrible|awful|annoy)"
)
# "If you have any other questions, call us" oferece, mas não pergunta
_CONDICIONAL = re.compile(r"(?i)\b(?:if|should|whenever|in case) (?:you|there)\b[^.?!]{0,40}$")


def _textos(falas: list[dict], item: Item) -> list[tuple[int, str]]:
    """Falas em que procurar. Uma hesitação parte a saudação em duas: "thank you for calling to" / "uh ICICI Bank"."""
    textos = [(i, limpar(falas[i]["texto"])) for i in janela(falas, item)]
    if item.trecho == "abertura":
        textos += [(j, f"{a} {b}") for (_, a), (j, b) in pairwise(textos) if a[-1] not in ".?!"]
    return textos


def _procurar(falas: list[dict], item: Item) -> int | None:
    achadas = []
    for i, texto in _textos(falas, item):
        for padrao in REGRAS[item.chave]:
            for achado in re.finditer(padrao, texto):
                if item.chave == "mais_ajuda" and _CONDICIONAL.search(texto[: achado.start()]):
                    continue
                achadas.append(i)
                break
    if not achadas:
        return None
    return achadas[-1] if item.trecho in ("fim", "despedida") else min(achadas)


def julgar(falas: list[dict]) -> dict[str, Parecer]:
    saida = {}
    for item in ITENS:
        prova = _procurar(falas, item)
        if prova is not None:
            saida[item.chave] = Parecer("sim", prova)
        elif item.chave == "empatia":
            queixas = sum(len(_PROBLEMA.findall(limpar(f["texto"]))) for f in falas if f["papel"] == "cliente")
            saida[item.chave] = Parecer("nao" if queixas >= 2 else "na")
        else:
            saida[item.chave] = Parecer("nao")
    return saida
