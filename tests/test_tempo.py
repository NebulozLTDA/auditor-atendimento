import pytest

from auditor.tempo import medir, unir


def test_unir_junta_so_o_que_esta_perto():
    assert unir([(3, 4), (0, 1), (1.3, 2)], 0.5) == [(0, 2), (3, 4)]


def test_medidas_de_uma_ligacao():
    t = medir({"atendente": [(1, 11), (40, 50)], "cliente": [(11, 21)]}, 60)
    assert t.fala_atendente == pytest.approx(20 / 30)
    assert t.silencio == pytest.approx(0.5)  # 1 + 19 + 10 de 60
    assert t.maior_silencio == 19  # o fim da gravação não conta
    assert t.silencios_longos == 1


def test_interrupcao_exige_sobreposicao():
    cliente = [(0, 10), (20, 30)]
    assert medir({"atendente": [(9.5, 15)], "cliente": cliente}, 30).interrupcoes_atendente == 0
    assert medir({"atendente": [(8, 15)], "cliente": cliente}, 30).interrupcoes_atendente == 1
    # Quem já estava falando quando o outro começou foi interrompido, não interrompeu
    assert medir({"atendente": [(15, 25)], "cliente": cliente}, 30).interrupcoes_atendente == 0


def test_ligacao_muda():
    t = medir({"atendente": [], "cliente": []}, 10)
    assert (t.fala_atendente, t.silencio, t.maior_silencio) == (0, 1, 0)
