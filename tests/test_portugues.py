from portugues import normalizar


def test_trecho_entre_parenteses_continua_na_referencia():
    assert normalizar("Seja firme (e não tenha medo), sempre.") == "seja firme e não tenha medo sempre"
