from auditor.transcricao import janelas, repartir


def test_junta_trechos_vizinhos_ate_encher_a_janela():
    trechos = [(0.0, 4.0), (6.0, 20.0), (22.0, 26.0), (60.0, 61.0)]
    assert janelas(trechos) == [[(0.0, 4.0), (6.0, 20.0)], [(22.0, 26.0)], [(60.0, 61.0)]]


def test_ligacao_sem_voz_nao_tem_janela():
    assert janelas([]) == []


def test_cada_palavra_volta_para_a_fala_em_que_foi_dita():
    trechos = [(10.0, 11.0), (13.0, 14.0), (15.0, 16.0)]
    pedacos = [" Bom", " dia", ".", " Obri", "gado", "."]
    # "gado" cai depois do limite da segunda fala, mas a palavra não se parte
    assert repartir(trechos, pedacos, [10.1, 10.5, 12.9, 13.2, 14.9, 15.0]) == ["Bom dia.", "Obrigado.", ""]


def test_janela_sem_texto():
    assert repartir([(0.0, 1.0)], [], []) == [""]
