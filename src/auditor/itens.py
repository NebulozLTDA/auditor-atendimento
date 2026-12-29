"""O checklist: o que se cobra do atendente e como cada método pergunta."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    chave: str
    nome: str
    criterio: str  # lido pelo LLM
    hipotese: str  # lida pelo classificador zero-shot
    trecho: str = "toda"  # onde procurar: "abertura", "fim" (metade final), "despedida" (últimas falas) ou "toda"


@dataclass(frozen=True)
class Parecer:
    valor: str  # "sim", "nao" ou "na"
    prova: int | None = None  # posição da fala que sustenta o "sim"
    nota: float | None = None  # quanto o método acredita no "sim", de 0 a 1


ITENS = (
    Item(
        "empresa",
        "Diz o nome da empresa",
        "In the opening, the agent says the name of the company, brand or department.",
        "The speaker says the name of their company.",
        "abertura",
    ),
    Item(
        "nome",
        "Diz o próprio nome",
        "The agent says their own first name to introduce themselves.",
        "The speaker introduces themselves by name.",
    ),
    Item(
        "oferece_ajuda",
        "Oferece ajuda",
        "In the opening, the agent asks how they can help the customer.",
        "The speaker asks how they can help.",
        "abertura",
    ),
    Item(
        "identifica_cliente",
        "Identifica o cliente",
        "The agent asks for or checks data that identifies the customer or their record: name, account, booking or order "
        "number, phone, email, date of birth or registered address. Asking about preferences, budget or dates does not count.",
        "The speaker asks for the customer's name, contact details or reference number.",
    ),
    Item(
        "empatia",
        "Reconhece o problema do cliente",
        "The agent apologises for the customer's problem or acknowledges how the customer feels. "
        "Asking the customer to repeat, or apologising for a wait, does not count.",
        "The speaker apologises for a problem or shows empathy.",
    ),
    Item(
        "proximo_passo",
        "Combina o próximo passo",
        "The agent says what will happen after the call or what each side will do next: "
        "a deadline, an email to be sent, a callback, a visit, a delivery, a document to bring.",
        "The speaker says what will happen next.",
    ),
    Item(
        "mais_ajuda",
        "Pergunta se precisa de mais algo",
        "Near the end, the agent asks the customer whether they need anything else. "
        "It must be a question; 'call us if you need anything' does not count.",
        "The speaker asks if the customer needs anything else.",
        "fim",
    ),
    Item(
        "despedida",
        "Encerra com cordialidade",
        "In the last lines, the agent thanks the customer for calling or says goodbye.",
        "The speaker says goodbye or thanks the customer.",
        "despedida",
    ),
)
POR_CHAVE = {i.chave: i for i in ITENS}

# Empatia só é cobrada de quem ouviu um problema
PROBLEMA = "The customer reports a problem, loss, mistake or something that upset them, not just a question or an order."
PROBLEMA_HIPOTESE = "The speaker complains about a problem."


def limpar(texto: str) -> str:
    """Tira as marcas de hesitação e de palavra cortada da transcrição humana."""
    texto = re.sub(r"\((?:uh|um|ah|hm|er)[\W]*\)|\b\w+~", " ", texto, flags=re.I)
    return re.sub(r"\s+([,.?!])", r"\1", re.sub(r"\s+", " ", texto)).strip(" ,")


def janela(falas: list[dict], item: Item) -> list[int]:
    """Posições das falas do atendente em que o item pode aparecer."""
    dele = [i for i, f in enumerate(falas) if f["papel"] == "atendente" and re.search(r"\w", limpar(f["texto"]))]
    if item.trecho == "abertura":
        return dele[:5]
    if item.trecho == "despedida":
        return dele[-5:]
    if item.trecho == "fim" and falas:
        meio = (falas[0]["inicio"] + falas[-1]["fim"]) / 2
        return [i for i in dele if falas[i]["inicio"] >= meio]
    return dele
