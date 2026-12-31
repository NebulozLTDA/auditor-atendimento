import pytest

from auditor.itens import limpar
from auditor.regras import julgar


def ligacao(*falas: str) -> list[dict]:
    """Falas no formato "A: texto" ou "C: texto", uma a cada 10 s."""
    return [
        {"inicio": i * 10.0, "fim": i * 10.0 + 8, "papel": "atendente" if f[0] == "A" else "cliente", "texto": f[3:]}
        for i, f in enumerate(falas)
    ]


def test_ligacao_completa():
    r = julgar(
        ligacao(
            "A: Thank you for calling Ship N Pack. My name is Erica, how may I help you?",
            "C: My package never arrived and I'm really upset.",
            "A: I'm so sorry to hear that. Can I have your order number?",
            "C: Four five six.",
            "A: You will receive an email within two days.",
            "C: Okay.",
            "A: Is there anything else I can help you with?",
            "C: No.",
            "A: Thank you, goodbye.",
        )
    )
    assert {k: (p.valor, p.prova) for k, p in r.items()} == {
        "empresa": ("sim", 0),
        "nome": ("sim", 0),
        "oferece_ajuda": ("sim", 0),
        "identifica_cliente": ("sim", 2),
        "empatia": ("sim", 2),
        "proximo_passo": ("sim", 4),
        "mais_ajuda": ("sim", 6),
        "despedida": ("sim", 8),
    }


@pytest.mark.parametrize(
    ("item", "fala"),
    [
        ("empresa", "Good morning. Thank you for calling. How can I assist you today?"),
        ("empresa", "Thank you for calling today."),
        ("nome", "What is your name please?"),
        ("nome", "This is The best option."),
        ("identifica_cliente", "What is your budget for the rent?"),
        ("mais_ajuda", "If you have any other questions, just call us."),
        ("mais_ajuda", "Let us know if there's anything else."),
        ("empatia", "Oh, no worries."),
        ("empatia", "I apologize for the wait."),
    ],
)
def test_nao_se_engana(item, fala):
    # A fala entra no fim também, para o item que só vale na segunda metade
    assert julgar(ligacao("C: Hi.", f"A: {fala}", "C: Okay.", f"A: {fala}"))[item].valor != "sim"


def test_so_o_atendente_conta():
    r = julgar(ligacao("C: Hi, my name is Anna. How can I help you? Goodbye.", "A: Mhm."))
    assert all(p.valor != "sim" for p in r.values())


def test_empatia_so_e_cobrada_quando_ha_problema():
    assert julgar(ligacao("C: I want to book a room.", "A: Sure."))["empatia"].valor == "na"
    assert julgar(ligacao("C: It's broken and I'm upset about this problem.", "A: Sure."))["empatia"].valor == "nao"


def test_ligacao_vazia():
    assert julgar([])["empresa"].valor == "nao"


def test_limpar_tira_hesitacao_e_palavra_cortada():
    assert limpar("(Uh) well (um,) I c~ can (ah) help .") == "well I can help."


@pytest.mark.parametrize(
    "abertura",
    [
        "Thank you for calling Acme Tools. How can I help you?",
        "recalling acme tools, how can I help you?",  # o telefone engoliu o "thank you" e a maiúscula
        "you for calling to uh acme tools. My name is Kelly.",
        "You're fruit to Acme power, Keely speaking.",
        "Good morning, this is Ticketmaster. My name is Caris.",
        "Okay, this is a hotel star. How can we help you?",
        "Aventura apartments, how can it help you?",
        "Good morning, accent insurance, needs speaking, how can I help you today?",
    ],
)
def test_empresa_com_transcricao_ruim(abertura):
    assert julgar(ligacao("A: " + abertura))["empresa"].valor == "sim"


def test_empresa_cortada_entre_duas_falas():
    r = julgar(ligacao("A: Hello, ma'am. Uh thank you for calling to", "C: Hi.", "A: uh A C M E Bank. How can I help you?"))
    assert (r["empresa"].valor, r["empresa"].prova) == ("sim", 2)


@pytest.mark.parametrize(
    "abertura",
    [
        "Hi there, how can I help you?",
        "Good morning to you, how may I help you?",
        "Thank you for calling, how can I help?",
        "Thank you for calling us today. How can I help?",
        "Thanks for calling back. How can I help?",
        "I see you're calling about your order. How can I help?",
        "Hello, this is Kelly. How can I help you?",
        "Good morning, Sarah speaking, how can I help?",
        "Yes ma'am, of course. How can I help you today?",
        "I'm happy to help. How can I assist you?",
        "Hello, good afternoon, sir. How can I help you?",
        "Hello, Kelly. How can I help you?",  # uma palavra só não basta: é o nome do cliente
        "This is the end, right. How can I help you?",
    ],
)
def test_abertura_sem_empresa(abertura):
    assert julgar(ligacao("A: " + abertura))["empresa"].valor == "nao"
