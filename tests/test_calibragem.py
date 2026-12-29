from auditor.calibragem import ajustar, aplicar
from auditor.itens import ITENS

BASE = {i.chave: (0.7, 3) for i in ITENS} | {"problema": (0.9, 1)}


def test_corte_por_item():
    r = aplicar(BASE, {"nome": 0.8})
    assert (r["empresa"].valor, r["empresa"].prova) == ("sim", 3)
    assert (r["nome"].valor, r["nome"].prova) == ("nao", None)  # falha não tem fala que a prove


def test_empatia_depende_de_haver_problema():
    assert aplicar(BASE, {})["empatia"].valor == "sim"
    assert aplicar(BASE | {"problema": (0.2, 1)}, {})["empatia"].valor == "na"


def test_ajustar_separa_mesmo_com_notas_todas_altas():
    certo = {i.chave: "sim" for i in ITENS}
    exemplos = [
        (BASE | {"nome": (n, 0)}, certo | {"nome": v}) for n, v in [(0.6, "nao"), (0.65, "nao"), (0.8, "sim"), (0.9, "sim")]
    ]
    cortes = ajustar(exemplos)
    assert 0.65 < cortes["nome"] < 0.8
    assert "empresa" not in cortes  # sem falha para aprender, fica o padrão


def test_ajustar_ignora_item_com_um_exemplo_so():
    certo = {i.chave: "sim" for i in ITENS}
    exemplos = [(BASE | {"nome": (n, 0)}, certo | {"nome": v}) for n, v in [(0.6, "nao"), (0.8, "sim"), (0.9, "sim")]]
    assert "nome" not in ajustar(exemplos)
