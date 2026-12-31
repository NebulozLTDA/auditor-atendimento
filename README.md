# Auditor de Atendimento

[English](README.en.md)

Recebe a gravação de uma ligação de call center e devolve a ficha dela: transcrição, tempos (quem falou quanto, pausas,
interrupções) e um checklist de 8 itens, cada um com a fala que o prova. Dois leitores independentes julgam o checklist.
Onde concordam, o veredito sai sozinho. Onde discordam, o item vai para uma pessoa.

Roda inteiro em CPU, com modelos abertos. A gravação não sai da máquina.

**[Ouça uma ligação auditada](https://nebulozltda.github.io/auditor-atendimento/)**, sem instalar nada.

![Ficha de uma ligação](docs/ficha.png)

## Resultados

111 ligações de teste em inglês (19,7 h, 14 sotaques, 62 atendentes), sem ajustes feitos sobre elas. São dois conjuntos: 56
do teste original e 55 sorteadas depois, para medir uma mudança na regra. As ligações são encenadas, com fala espontânea. "Telefone" é o mesmo áudio passado por banda de 300 a 3400 Hz,
8 kHz e mu-law, o que a rede telefônica faz. Máquina: 4 núcleos, sem GPU.

### Quanto da auditoria pode ser automática

888 vereditos (111 ligações, 8 itens), a partir do áudio de telefone. IC 95% entre parênteses:

| | Teste original (56) | Ligações novas (55) |
|---|---|---|
| Vereditos automáticos | 77,7% | 77,5% |
| Acerto dos automáticos | 90,8% (87,6 a 93,9) | 87,7% (83,9 a 91,6) |
| Falhas apontadas sozinhas | 72 de 96 | 54 de 71 |
| Falhas mandadas para revisão | 17 de 96 | 14 de 71 |
| **Falhas que passaram** | **7 de 96** | **3 de 71** |
| Alarmes falsos | 21 | 36 |

Nos dois conjuntos juntos, uma pessoa revisa 199 itens, em vez de 888, e 157 das 167 falhas chegam até ela ou são apontadas.
**Mais de um em cada dez vereditos automáticos ainda está errado** (74 de 689), então a ficha serve para orientar o
supervisor, não para punir sozinha.

Nas 28 ligações de ajuste, com áudio original, o acerto era de 96,9%. Parte da queda é o telefone, parte é que os cortes
foram ajustados naquelas ligações.

### Quanto a transcrição automática custa

O checklist só com a regra (expressões regulares), nas 56 ligações do teste original, mudando a transcrição que ela lê. Há 96 falhas de
atendimento para achar. IC 95% entre parênteses.

| Transcrição | Falhas achadas | Precisão | Alarmes falsos |
|---|---|---|---|
| Humana | 84 de 96 | 0,76 (0,68 a 0,85) | 26 |
| Automática, áudio original | 83 de 96 | 0,69 (0,60 a 0,78) | 38 |
| Automática, telefone | 84 de 96 | 0,66 (0,58 a 0,76) | 43 |

**Transcrever mal não esconde falhas, inventa.** Quando o modelo erra o nome da empresa ou engole a saudação, a regra não
encontra a prova e acusa o atendente. Quem audita com transcrição automática sem revisão pune gente que cumpriu o roteiro.

O segundo leitor corta esses alarmes. No áudio de telefone:

| Quem julga | Falhas achadas | Alarmes falsos | Falhas perdidas |
|---|---|---|---|
| Só a regra | 84 de 96 | 43 | 12 |
| Só o LLM (Qwen3.5 2B) | 77 de 96 | 73 | 19 |
| Os dois, com revisão na dúvida | 72 de 96, mais 17 em revisão | 21 | 7 |

O LLM sozinho é o pior dos três. Ele vale como segunda opinião porque erra em lugares diferentes da regra.

### Duas tentativas de acusar menos

Em 31/12/2026, olhando as 28 ligações de ajuste em áudio de telefone, fiz duas mudanças. Fechei as duas antes de rotular as
55 ligações novas. Resultado nas 111 ligações de teste, com uma mudança somada à outra:

| | Antes | Regra nova | Regra nova e cortes de telefone |
|---|---|---|---|
| Vereditos automáticos | 681 | 689 | 690 |
| Automáticos certos | 607 | 615 | 623 |
| Alarmes falsos | 58 | 57 | 45 |
| Falhas apontadas sozinhas | 126 | 126 | 115 |
| Falhas que passaram | 9 | 10 | 13 |

- **Nome da empresa, adotada.** "Thank you for calling Motel Six" virou "recalling motel sick" na transcrição, e a regra não
  achava o nome. Agora ela o aceita, mesmo errado, se estiver no lugar certo da saudação. Oito itens saíram da revisão com a
  resposta certa, e uma falha a mais passou. Os alarmes quase não mudaram, embora nas ligações de ajuste caíssem de 9 para 4.
- **Cortes do LLM ajustados no telefone, descartada.** No ajuste, validando uma ligação de cada vez, os vereditos automáticos
  iam de 72% para 79%. No teste, esse ganho sumiu. O que sobra é uma troca: 12 acusações injustas a menos por 11 falhas
  apontadas a menos, 3 delas perdidas de vez.

### Transcrição

Erro por palavra (WER) do Parakeet TDT 0.6B v3 em int8:

| Áudio | Original | Telefone |
|---|---|---|
| Inglês, call center (82 mil palavras) | 9,7% (8,2 a 11,2) | 13,0% (11,0 a 15,1) |
| Português, frases lidas (100 frases, 20 min) | 8,1% (5,6 a 11,2) | 10,9% (8,0 a 14,2) |

A média esconde o sotaque. Com áudio de telefone, o erro vai de 5,5% (Canadá) a 27,0% (Singapura), com 4 ligações por
sotaque. Um call center com atendentes de várias regiões seria auditado com réguas diferentes.

Em português, o Whisper small fez 10,7% no original e 13,3% no telefone, nas mesmas 100 frases. Os intervalos se
sobrepõem, então a escolha pelo Parakeet é pela velocidade: 24 vezes mais rápido que a fala, contra 4 do Whisper.

### Tempos

Detector de voz contra a marcação humana, áudio de telefone:

| Medida | Mediana humana | Mediana medida | Erro médio | Correlação |
|---|---|---|---|---|
| Fala do atendente | 64% | 66% | 1,8 ponto | 0,96 |
| Silêncio | 18% | 23% | 5,9 pontos | 0,88 |
| Maior pausa | 5,2 s | 8,1 s | 2,9 s | 0,86 |
| Interrupções do atendente | 2 | 1 | 1,9 | 0,73 |

A divisão da fala é confiável. A contagem de interrupções serve para comparar ligações, não como número exato.

## Como funciona

```
gravação em 2 canais ──> detector de voz ──> tempos
        │                (Silero)
        └──> transcrição por canal ──> regra ──────────┐
             (Parakeet)       │                        ├──> concordam: veredito com a prova
                              └──────> LLM local ──────┘    discordam: revisão humana
```

| Etapa | Arquivo | Decisão que vale explicar |
|---|---|---|
| Transcrição | `transcricao.py` | Um canal por pessoa, como a central telefônica grava. Dispensa adivinhar quem falou e preserva a interrupção. |
| Tempos | `tempo.py` | Interrupção só conta se os dois seguem falando juntos por 0,8 s. "Aham" não é interrupção. |
| Regra | `regras.py` | Lê só o trecho da ligação em que o item vale: saudação no começo, despedida no fim. Na saudação, a posição vale mais que a grafia, porque o telefone deforma os nomes. |
| LLM | `llm.py` | Primeiro aponta a fala, depois julga só ela. A fala é escolhida entre números válidos, então a prova sempre existe. |
| Calibragem | `calibragem.py` | Qwen3.5 2B diz "sim" para quase tudo: falha clara recebe nota acima de 0,6. A ordem das notas é boa, então cada item tem seu corte, ajustado fora do teste. |
| Ficha | `relatorio.py` | HTML num arquivo só. Clicar no item leva à fala e toca o áudio. |
| API | `api.py` | Aceita o áudio, responde na hora e audita em fila. A fila sobrevive a uma reinicialização. |

O classificador zero-shot (mDeBERTa) foi testado como segundo leitor e descartado. Nas 28 ligações de ajuste, validando
uma de cada vez, 22% das falhas que ele apontou eram reais, contra 56% do LLM.

## Rodar

Precisa de [uv](https://docs.astral.sh/uv/). Os modelos (cerca de 2 GB) baixam na primeira execução. O áudio precisa ter
dois canais, um por pessoa.

```bash
uv run auditor ligacao.wav --atendente 1
```

A API:

```bash
uv run uvicorn auditor.api:app
curl --data-binary @ligacao.wav "http://localhost:8000/auditorias?canal_atendente=1"
```

A resposta traz o `id`. A ficha fica em `/auditorias/<id>/relatorio` e os dados em `/auditorias/<id>`. A API não tem
autenticação: ponha uma na frente antes de expor.

### Velocidade

Uma ligação de 10,4 min, em 4 núcleos:

| Instalação | Tempo total |
|---|---|
| Pacote pronto do llama.cpp, o que o `uv` baixa | 2 min 26 s |
| llama.cpp compilado para a máquina | cerca de 1 min 34 s |

No segundo caso, são 9 s no detector de voz, 38 s na transcrição e 48 s no LLM. Só vale a pena em CPU com AVX-512, e
precisa de um compilador C++:

```bash
CMAKE_ARGS="-DGGML_NATIVE=ON" uv pip install --no-binary llama-cpp-python --reinstall-package llama-cpp-python llama-cpp-python==0.3.38
uv run auditor ligacao.wav --atendente 1
```

**A instalação também mexe no veredito.** As duas arredondam diferente, e isso move as notas do LLM. Os números deste README
são da versão compilada; as 55 ligações novas passaram por outra máquina, com outra compilação. Em 6 ligações de ajuste, 3 dos
48 pareceres do LLM mudaram de uma para a outra. Se a decisão importa, refaça os cortes na máquina que vai rodar, com
`evals/calibrar.py`.

## Avaliar

```bash
uv run python evals/amostra.py
uv run python evals/transcrever.py limpo
uv run python evals/transcrever.py telefone teste
uv run python evals/wer.py teste telefone
uv run python evals/tempos.py teste telefone
uv run python evals/checklist.py regra teste telefone
uv run python evals/triagem.py llm teste telefone   # troque teste por teste2 para as ligações novas
uv run python evals/portugues.py parakeet
uv run python evals/velocidade.py
uv run pytest
```

- 28 ligações formam o conjunto `dev`, o único usado para escrever as regras e ajustar os cortes. Nenhum atendente dele
  aparece nos conjuntos de teste.
- `teste2` são as 55 ligações novas. 49 dos 55 atendentes já estavam no `teste`, com outras ligações, porque o conjunto de
  dados quase não tem atendentes inéditos.
- Os números medidos ficam em `evals/resultados/`.

### Proteção contra piora

Todo pull request passa por duas verificações: `testes`, que roda os testes unitários e o ruff, e `portao`. Os testes não
carregam os modelos.

A `portao` é o [Portão de Qualidade](https://github.com/NebulozLTDA/portao-qualidade), que compara a regra nova
com a atual nas 28 ligações de ajuste e bloqueia se ela piorou. Para rodar antes de enviar:

```bash
uvx --from git+https://github.com/NebulozLTDA/portao-qualidade portao rodar --base origin/main
```

Ele enxerga quedas de 3,6 pontos ou mais; as menores costumam passar. Só vigia a regra, lendo transcrição humana. Mudança na
transcrição, nos tempos ou no LLM continua pedindo os comandos acima, rodados à mão.

## Limites conhecidos

- **O checklist só foi medido em inglês**, e a regra só lê inglês. Não achei gravação pública de call center brasileiro.
  Em português, só a transcrição foi testada, com frases lidas em voz alta, que são mais fáceis que uma ligação.
- **Os rótulos são de IA, não de gente.** Modelos leram as transcrições humanas com o guia `evals/CRITERIOS.md`. Um segundo
  modelo refez 56 das 111 ligações de teste e concordou em 93% ou mais de cada item. Os dois podem errar do mesmo jeito.
- As ligações são encenadas. Cliente de verdade fala por cima, com barulho e raiva.
- Alguns itens têm poucas falhas no teste (empatia 8, despedida 7, próximo passo 6). O total é mais confiável que cada item.
- Um nono item, "confirma o entendimento", saiu antes de qualquer medição: os rotuladores deram "sim" em 78 de 84 ligações e
  não concordaram nas exceções.
- O telefone é simulado. Perda de pacote e eco ficaram de fora.

## Dados

[AppTek Call-Center Dialogues](https://huggingface.co/datasets/apptek-com/apptek_callcenter_dialogues) (CC BY-SA 4.0), que
os autores destinam a avaliação, e [FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0). O único áudio neste
repositório é o da [demonstração](docs/LICENCA.md), montada por `evals/demonstracao.py`. Ela e a imagem acima mostram ligações
do primeiro conjunto e seguem a licença dele, assim como as transcrições de 28 ligações em
[`evals/portao/`](evals/portao/LICENCA.md).

## Licença

O código está sob a licença [MIT](LICENSE). Ela não cobre as ligações da AppTek, que seguem a CC BY-SA 4.0: os arquivos de
[`docs/`](docs/LICENCA.md), as transcrições de [`evals/portao/`](evals/portao/LICENCA.md) e as falas citadas nos testes. Os
modelos são baixados à parte e têm licenças próprias.
