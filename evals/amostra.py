"""Sorteia as ligações da avaliação e baixa os dois canais de cada uma.

A divisão é por atendente: quem aparece no dev nunca aparece no teste. Sem isso, uma regra ajustada ao jeito
de falar de um atendente do dev pareceria melhor do que é.
"""

import json
import random
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).parent.parent
AUDIO = RAIZ / "data" / "apptek"
BASE = "https://huggingface.co/datasets/apptek-com/apptek_callcenter_dialogues/resolve/main"
SOTAQUES = [
    "en-AU", "en-CA", "en-CN", "en-GB", "en-GB_SCT", "en-GB_WLS", "en-IE",
    "en-IN", "en-MX", "en-SG", "en-US_Aave", "en-US_General", "en-US_Southern", "en-ZA",
]  # fmt: skip
POR_SOTAQUE = {"dev": 2, "teste": 4}


def baixar(url: str, destino: Path) -> None:
    if destino.exists():
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_suffix(".parcial")
    for tentativa in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as resposta:
                parcial.write_bytes(resposta.read())
            parcial.rename(destino)
            return
        except OSError:
            if tentativa == 3:
                raise


def ler(caminho: Path) -> list[dict]:
    return [json.loads(linha) for linha in caminho.read_text().splitlines() if linha.strip()]


def sortear(ligacoes: list[dict], sorteio: random.Random) -> dict[str, list[dict]]:
    """Escolhe atendentes para o dev até completar a cota; os demais ficam para o teste."""
    por_atendente = defaultdict(list)
    for ligacao in ligacoes:
        por_atendente[ligacao["atendente"]].append(ligacao)
    atendentes = sorted(por_atendente)
    sorteio.shuffle(atendentes)
    escolha = {}
    for parte, reservados in (
        ("dev", atendentes[: len(atendentes) // 3]),
        ("teste", atendentes[len(atendentes) // 3 :]),
    ):
        filas = [sorteio.sample(por_atendente[a], len(por_atendente[a])) for a in reservados]
        escolhidas = []
        # Um de cada atendente por rodada, para nenhum dominar a amostra
        while len(escolhidas) < POR_SOTAQUE[parte] and any(filas):
            for fila in filas:
                if fila and len(escolhidas) < POR_SOTAQUE[parte]:
                    escolhidas.append(fila.pop())
        escolha[parte] = escolhidas
    return escolha


def main() -> None:
    sorteio = random.Random(2027)
    baixar(f"{BASE}/word_mappings.py", AUDIO / "word_mappings.py")
    manifesto, arquivos = [], []
    for sotaque in SOTAQUES:
        falas = AUDIO / f"falas_{sotaque}.jsonl"
        canais = AUDIO / f"canais_{sotaque}.jsonl"
        baixar(f"{BASE}/diarization/{sotaque}/metadata.jsonl", falas)
        baixar(f"{BASE}/test/{sotaque}/metadata.jsonl", canais)
        canal = {Path(c["file_name"]).stem: c for c in ler(canais)}
        ligacoes = []
        for ligacao in ler(falas):
            id_ = Path(ligacao["file_name"]).stem
            papeis = {canal[f"{id_}_channel{n}"]["role"]: n for n in (1, 2) if f"{id_}_channel{n}" in canal}
            if set(papeis) != {"agent", "customer"}:
                continue
            atendente = canal[f"{id_}_channel{papeis['agent']}"]["speaker_id"]
            ligacoes.append(
                {
                    "id": id_,
                    "sotaque": sotaque,
                    "dominio": ligacao["domain"],
                    "duracao": ligacao["duration"],
                    "atendente": atendente,
                    "canais": {"atendente": papeis["agent"], "cliente": papeis["customer"]},
                }
            )
        for parte, escolhidas in sortear(ligacoes, sorteio).items():
            for ligacao in escolhidas:
                manifesto.append({"parte": parte, **ligacao})
                for n in (1, 2):
                    nome = f"{ligacao['id']}_channel{n}.wav"
                    arquivos.append((f"{BASE}/test/{sotaque}/audio/{nome}", AUDIO / "audio" / nome))
    manifesto.sort(key=lambda m: (m["parte"], m["id"]))
    (RAIZ / "evals" / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=1) + "\n")
    with ThreadPoolExecutor(8) as fila:
        list(fila.map(lambda par: baixar(*par), arquivos))
    for parte in POR_SOTAQUE:
        do_lado = [m for m in manifesto if m["parte"] == parte]
        horas = sum(m["duracao"] for m in do_lado) / 3600
        print(f"{parte}: {len(do_lado)} ligações, {horas:.1f} h, {len({m['atendente'] for m in do_lado})} atendentes")


if __name__ == "__main__":
    main()
