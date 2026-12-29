"""O que o relógio diz da ligação, sem depender da transcrição."""

from dataclasses import asdict, dataclass

Intervalo = tuple[float, float]


@dataclass
class Tempos:
    duracao: float
    fala_atendente: float  # fração da fala total que é do atendente
    silencio: float  # fração da ligação em que ninguém fala
    maior_silencio: float  # segundos
    silencios_longos: int  # pausas de 10 s ou mais
    interrupcoes_atendente: int  # vezes em que o atendente fala por cima do cliente

    def dict(self) -> dict:
        return {k: round(v, 3) for k, v in asdict(self).items()}


def unir(intervalos: list[Intervalo], folga: float = 0.0) -> list[Intervalo]:
    """Junta intervalos que se tocam ou distam até `folga` segundos."""
    saida: list[Intervalo] = []
    for inicio, fim in sorted(intervalos):
        if saida and inicio - saida[-1][1] <= folga:
            saida[-1] = (saida[-1][0], max(saida[-1][1], fim))
        else:
            saida.append((inicio, fim))
    return saida


def _soma(intervalos: list[Intervalo]) -> float:
    return sum(fim - inicio for inicio, fim in intervalos)


def _interrupcoes(quem: list[Intervalo], outro: list[Intervalo], minimo: float) -> int:
    """Conta quando `quem` começa a falar com o outro no meio da fala e os dois seguem juntos por `minimo` segundos.

    O mínimo separa interrupção de "aham": quem só confirma que está ouvindo para antes disso.
    """
    total = 0
    for inicio, fim in quem:
        for outro_inicio, outro_fim in outro:
            if outro_inicio < inicio < outro_fim and min(fim, outro_fim) - inicio >= minimo:
                total += 1
                break
    return total


def medir(voz: dict[str, list[Intervalo]], duracao: float, sobreposicao: float = 0.8) -> Tempos:
    """Calcula os tempos. `sobreposicao` é quanto os dois precisam falar juntos para contar como interrupção.

    Os 0,8 s foram ajustados nas ligações de dev, para a contagem bater com a de gente.
    """
    # Pausa de respiração dentro da mesma fala não separa turnos
    atendente, cliente = unir(voz["atendente"], 0.5), unir(voz["cliente"], 0.5)
    juntos = unir(atendente + cliente)
    bordas = [0.0, *(ponto for intervalo in juntos for ponto in intervalo), duracao]
    pausas = [max(0.0, bordas[i + 1] - bordas[i]) for i in range(0, len(bordas), 2)]
    fala = _soma(atendente) + _soma(cliente)
    return Tempos(
        duracao=duracao,
        fala_atendente=_soma(atendente) / fala if fala else 0.0,
        silencio=sum(pausas) / duracao if duracao else 0.0,
        maior_silencio=max(pausas[1:-1], default=0.0),  # antes do alô e depois do tchau não contam
        silencios_longos=sum(p >= 10 for p in pausas[1:-1]),
        interrupcoes_atendente=_interrupcoes(atendente, cliente, sobreposicao),
    )
