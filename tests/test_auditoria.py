import io
import time

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from auditor.api import criar
from auditor.auditoria import Auditor, decidir
from auditor.itens import ITENS, Parecer
from auditor.relatorio import html
from auditor.telefone import passar_pelo_telefone
from auditor.transcricao import Fala, ler_canais


class TranscritorFalso:
    """Devolve uma fala por canal, com o volume do canal no texto, para conferir quem é quem."""

    def voz(self, onda):
        return [(0.0, 1.0)]

    def falas(self, onda, papel):
        return [Fala(0.0 if papel == "atendente" else 1.0, 2.0, papel, f"volume {onda.max():.1f} <script>")]


@pytest.fixture
def estereo(tmp_path):
    caminho = tmp_path / "ligacao.wav"
    sf.write(caminho, np.stack([np.full(16000, 0.2), np.full(16000, 0.8)], axis=1), 16000, subtype="FLOAT")
    return caminho


def test_decidir_manda_divergencia_para_revisao():
    assert decidir(Parecer("sim", 3), Parecer("sim", 9)).situacao == "sim"
    assert decidir(Parecer("nao"), None).situacao == "nao"
    d = decidir(Parecer("nao"), Parecer("sim", 9))
    assert (d.situacao, d.prova) == ("revisar", 9)


def test_canal_do_atendente(estereo):
    auditor = Auditor(TranscritorFalso())
    assert auditor.auditar(estereo, 1)["falas"][0]["texto"].startswith("volume 0.2")
    assert auditor.auditar(estereo, 2)["falas"][0]["texto"].startswith("volume 0.8")


def test_recusa_gravacao_de_um_canal(tmp_path):
    sf.write(tmp_path / "mono.wav", np.zeros(16000), 16000)
    with pytest.raises(ValueError, match="2 canais"):
        Auditor(TranscritorFalso()).auditar(tmp_path / "mono.wav")


def test_segundo_leitor_entra_na_decisao(estereo):
    def discorda(falas):
        return {i.chave: Parecer("sim", 0) for i in ITENS}

    ficha = Auditor(TranscritorFalso(), discorda).auditar(estereo)
    assert ficha["itens"]["empresa"]["situacao"] == "revisar"


def test_relatorio_escapa_o_que_vem_da_ligacao(estereo):
    pagina = html(Auditor(TranscritorFalso()).auditar(estereo), "<b>x</b>")
    assert "volume 0.2 &lt;script&gt;" in pagina
    assert "<b>x</b>" not in pagina and "0.2 <script>" not in pagina


def test_relatorio_avisa_quando_corta_a_prova():
    falas = [Fala(0.0, 2.0, "atendente", "Thank you for calling Acme Bank, how can I help you? " + "palavra " * 60).dict()]
    pagina = html(Auditor(TranscritorFalso()).montar(falas, {"atendente": [(0, 2)], "cliente": []}, 3), "x")
    assert "palavra…”" in pagina


def test_telefone_corta_agudos_e_mantem_a_fala():
    t = np.arange(16000) / 16000
    grave, agudo = (0.3 * np.sin(2 * np.pi * f * t).astype(np.float32) for f in (1000, 6000))
    assert passar_pelo_telefone(grave).std() == pytest.approx(grave.std(), rel=0.05)
    assert passar_pelo_telefone(agudo).std() < 0.02
    assert len(passar_pelo_telefone(grave)) == len(grave)


def test_ler_canais_reamostra_8khz(tmp_path):
    sf.write(tmp_path / "tel.wav", np.zeros((8000, 2)), 8000)
    assert ler_canais(tmp_path / "tel.wav").shape == (2, 16000)


def esperar(cliente, id_):
    for _ in range(100):
        dados = cliente.get(f"/auditorias/{id_}").json()
        if dados["situacao"] != "na fila":
            return dados
        time.sleep(0.02)
    raise AssertionError("a auditoria não terminou")


def test_api_do_envio_ao_relatorio(tmp_path, estereo):
    with TestClient(criar(Auditor(TranscritorFalso()), tmp_path / "fila")) as cliente:
        resposta = cliente.post("/auditorias?canal_atendente=2", content=estereo.read_bytes())
        assert resposta.status_code == 202
        id_ = resposta.json()["id"]
        assert esperar(cliente, id_)["ficha"]["falas"][0]["texto"].startswith("volume 0.8")
        assert "Transcrição" in cliente.get(f"/auditorias/{id_}/relatorio").text
        assert cliente.get(f"/auditorias/{id_}/audio").content == estereo.read_bytes()


def test_api_audio_ruim_vira_erro_e_a_fila_segue(tmp_path, estereo):
    with TestClient(criar(Auditor(TranscritorFalso()), tmp_path / "fila")) as cliente:
        ruim = cliente.post("/auditorias", content=io.BytesIO(b"nada disso").read()).json()["id"]
        bom = cliente.post("/auditorias", content=estereo.read_bytes()).json()["id"]
        assert esperar(cliente, ruim)["erro"] == "não consegui ler o áudio. Use WAV, FLAC ou OGG"
        assert cliente.get(f"/auditorias/{ruim}/relatorio").status_code == 409
        assert esperar(cliente, bom)["situacao"] == "pronta"


def test_api_nao_mostra_o_erro_interno(tmp_path, estereo):
    class Quebrado:
        def auditar(self, caminho, canal_atendente):
            raise RuntimeError(f"modelo ausente em {caminho}")

    with TestClient(criar(Quebrado(), tmp_path / "fila")) as cliente:
        id_ = cliente.post("/auditorias", content=estereo.read_bytes()).json()["id"]
        assert esperar(cliente, id_) == {"id": id_, "canal_atendente": 1, "situacao": "erro", "erro": "falha ao auditar"}


def test_api_retoma_o_que_ficou_na_fila(tmp_path, estereo):
    pasta, id_ = tmp_path / "fila", "a" * 32
    pasta.mkdir()
    (pasta / f"{id_}.audio").write_bytes(estereo.read_bytes())
    (pasta / f"{id_}.json").write_text(f'{{"id": "{id_}", "situacao": "na fila", "canal_atendente": 1}}')
    with TestClient(criar(Auditor(TranscritorFalso()), pasta)) as cliente:
        assert esperar(cliente, id_)["situacao"] == "pronta"


@pytest.mark.parametrize(
    ("metodo", "rota", "codigo"),
    [
        ("get", "/auditorias/nao-existe", 404),
        ("get", "/auditorias/..%2F..%2Fsegredo", 404),
        ("post", "/auditorias", 422),
        ("post", "/auditorias?canal_atendente=3", 422),
    ],
)
def test_api_recusa(tmp_path, metodo, rota, codigo):
    with TestClient(criar(Auditor(TranscritorFalso()), tmp_path / "fila")) as cliente:
        assert getattr(cliente, metodo)(rota).status_code == codigo
