# Auditor de Atendimento (Call Center Auditor)

[Português](README.md)

Takes the recording of a call center call and returns its report: transcript, timings (who spoke how much, pauses,
interruptions) and an 8-item checklist, each item with the line that proves it. Two independent readers judge the checklist.
Where they agree, the verdict comes out on its own. Where they disagree, the item goes to a person.

It runs entirely on CPU, with open models. The recording never leaves the machine.

**[Listen to an audited call](https://nebulozltda.github.io/auditor-atendimento/)**, with nothing to install. The call is in
English, the report in Portuguese.

![Report of one call, in Portuguese](docs/ficha.png)

The code, the commands and the report are in Portuguese. In the image, two items failed ("Falhou"), one goes to review
("Revisar") because the readers disagree, four passed ("Cumpriu") and one doesn't apply ("Não se aplica"). Below the checklist
are the timings and the timeline of who spoke when. The 8 items: says the company's name, says their own name, offers help,
identifies the customer, acknowledges the customer's problem, agrees on the next step, asks if anything else is needed, closes
politely.

## Results

111 test calls in English (19.7 h, 14 accents, 62 agents), with no tuning done on them. They come in two sets: 56 from the
original test and 55 drawn later, to measure a change to the rule. The calls are staged, with spontaneous speech. "Telephone" is the same audio passed through a 300 to 3400 Hz band, 8 kHz and mu-law, which is what the telephone
network does. Machine: 4 cores, no GPU.

### How much of the audit can be automatic

888 verdicts (111 calls, 8 items), from telephone audio. 95% CI in parentheses:

| | Original test (56) | New calls (55) |
|---|---|---|
| Automatic verdicts | 78.8% | 78.2% |
| Accuracy of the automatic ones | 92.6% (90.0 to 94.9) | 90.1% (87.0 to 93.2) |
| Failures flagged automatically | 73 of 96 | 53 of 71 |
| Failures sent to review | 18 of 96 | 13 of 71 |
| **Failures missed** | **5 of 96** | **5 of 71** |
| False alarms | 20 | 26 |

Over both sets, a person reviews 191 items instead of 888, and 157 of the 167 failures reach them or are flagged. **About
one in twelve automatic verdicts is still wrong** (60 of 697), so the report is there to guide the supervisor, not to punish on
its own.

On the 28 tuning calls, with the original audio, accuracy is 96.8%. Part of the drop is the telephone, part is that the
cutoffs were tuned on those calls.

### What automatic transcription costs

The checklist with the rule alone (regular expressions), on the 56 original test calls, changing the transcript it reads. There are 96
service failures to find. 95% CI in parentheses.

| Transcript | Failures found | Precision | False alarms |
|---|---|---|---|
| Human | 84 of 96 | 0.76 (0.68 to 0.85) | 26 |
| Automatic, original audio | 83 of 96 | 0.68 (0.59 to 0.77) | 39 |
| Automatic, telephone | 85 of 96 | 0.66 (0.58 to 0.75) | 43 |

**Bad transcription doesn't hide failures, it invents them.** When the model gets the company's name wrong or swallows the
greeting, the rule doesn't find the proof and accuses the agent. Auditing with automatic transcripts and no review punishes
people who followed the script.

The second reader cuts those alarms. On telephone audio:

| Who judges | Failures found | False alarms | Failures missed |
|---|---|---|---|
| Rule alone | 85 of 96 | 43 | 11 |
| LLM alone (Qwen3.5 2B) | 78 of 96 | 62 | 18 |
| Both, with review when in doubt | 73 of 96, plus 18 in review | 20 | 5 |

The LLM alone is the worst of the three. It is worth having as a second opinion because it errs in different places from the
rule.

### Two attempts at accusing less

On December 31, 2026, looking at the 28 tuning calls in telephone audio, I made two changes. Both were final before the 55 new
calls were labelled. Results on the 111 test calls, one change on top of the other. The numbers are from before the
[change to the audio cutting](#how-the-audio-is-cut), which came later:

| | Before | New rule | New rule and telephone cutoffs |
|---|---|---|---|
| Automatic verdicts | 681 | 689 | 690 |
| Correct automatic verdicts | 607 | 615 | 623 |
| False alarms | 58 | 57 | 45 |
| Failures flagged automatically | 126 | 126 | 115 |
| Failures missed | 9 | 10 | 13 |

- **Company name, adopted.** "Thank you for calling Motel Six" became "recalling motel sick" in the transcript, and the rule
  couldn't find the name. Now it accepts the name, even misspelled, if it is in the right place in the greeting. Eight items
  left review with the right answer, and one more failure was missed. The alarms barely moved, although on the tuning calls
  they fell from 9 to 4.
- **LLM cutoffs tuned on the telephone, dropped.** On the tuning calls, validating one at a time, automatic verdicts went from
  72% to 79%. On the test that gain was gone. What is left is a trade: 12 fewer unfair accusations for 11 fewer flagged
  failures, 3 of them missed for good.

### Transcription

Word error rate (WER) of Parakeet TDT 0.6B v3 in int8:

| Audio | Original | Telephone |
|---|---|---|
| English, call center (82 thousand words) | 8.7% (7.4 to 9.9) | 10.4% (8.8 to 12.2) |
| Portuguese, read sentences (100 recordings, 20 min) | 5.2% (4.1 to 6.5) | 7.0% (5.5 to 8.8) |

The average hides the accent. With telephone audio, the error goes from 4.1% (Canada) to 21.4% (Singapore), with 4 calls per
accent. A call center with agents from several regions would be audited with different yardsticks.

In Portuguese, Whisper small got 7.5% on the original and 10.2% on the telephone, on the same recordings. The intervals
overlap, so Parakeet was chosen for speed: 28 times faster than speech, against 5 for Whisper.

### How the audio is cut

Before, each stretch between two pauses went to Parakeet alone. It picks the language by itself, out of 25, and a short stretch
lacks context: it swapped words and even wrote "No sé qué es lo que" in a call in English. Now it hears windows of up to 25 s,
with several stretches and the pauses between them, and each word goes back to its line by the moment it was said. I chose the
change on the 28 tuning calls and froze it before measuring on the 111 test calls, in telephone audio:

| | Before | Now | Difference (95% CI) |
|---|---|---|---|
| Word error rate | 13.1% | 10.7% | -2.4 points (-2.9 to -2.0) |
| Accuracy of the automatic verdicts | 89.4% | 91.4% | +2.0 points (0.0 to 3.9) |
| False alarms | 59 | 46 | -13 (-25 to -1) |
| Failures missed | 9 | 10 | +1 (-4 to +6) |

- **Transcription improved more than the report did.** The error fell in 104 of the 111 calls and rose in 6. In the report, the
  gain is fewer unfair accusations. Missed failures did not go down.
- **With the original audio, the report gained nothing.** The error fell from 9.7% to 8.7% on the 56 original test calls, but the
  rule still finds 83 failures, and false alarms went from 38 to 39.
- **The first hypothesis was wrong.** It looked like the cut was eating the start of words. Giving each stretch more margin
  made transcription worse on the tuning calls, from 13.4% to 13.7%.
- **The cost is small.** On a 10.4 min call, transcription takes about 2 s longer.

### Timings

Voice detector against human annotation, telephone audio:

| Measure | Human median | Measured median | Mean error | Correlation |
|---|---|---|---|---|
| Agent's share of speech | 64% | 66% | 1.8 points | 0.96 |
| Silence | 18% | 23% | 5.9 points | 0.88 |
| Longest pause | 5.2 s | 8.1 s | 2.9 s | 0.86 |
| Interruptions by the agent | 2 | 1 | 1.9 | 0.73 |

The split of speech is reliable. The interruption count is good for comparing calls, not as an exact number.

## How it works

```
2-channel recording ──> voice detector ──> timings
        │                (Silero)
        └──> transcription per channel ──> rule ───────┐
             (Parakeet)       │                        ├──> agree: verdict with the proof
                              └──────> local LLM ──────┘    disagree: human review
```

| Stage | File | The decision worth explaining |
|---|---|---|
| Transcription | `transcricao.py` | One channel per person, the way the phone system records. No need to guess who spoke, and interruptions are preserved. The model hears windows of up to 25 s, because a short stretch lacks context. |
| Timings | `tempo.py` | An interruption only counts if both keep talking at once for 0.8 s. "Uh-huh" is not an interruption. |
| Rule | `regras.py` | Reads only the part of the call where the item applies: greeting at the start, goodbye at the end. In the greeting, position counts more than spelling, because the telephone garbles names. |
| LLM | `llm.py` | First points to the line, then judges only that line. The line is chosen among valid numbers, so the proof always exists. |
| Calibration | `calibragem.py` | Qwen3.5 2B says "yes" to almost everything: a clear failure scores above 0.6. The order of the scores is good, so each item has its own cutoff, tuned outside the test. |
| Report | `relatorio.py` | HTML in a single file. Clicking the item goes to the line and plays the audio. |
| API | `api.py` | Takes the audio, answers right away and audits in a queue. The queue survives a restart. |

The zero-shot classifier (mDeBERTa) was tested as the second reader and dropped. On the 28 tuning calls, validating one at a
time, 20% of the failures it flagged were real, against 47% for the LLM.

## Run it

You need [uv](https://docs.astral.sh/uv/). The models (about 2 GB) are downloaded on the first run. The audio must have two
channels, one per person.

```bash
uv run auditor ligacao.wav --atendente 1
```

`--atendente` is the channel the agent speaks on, 1 or 2.

The API:

```bash
uv run uvicorn auditor.api:app
curl --data-binary @ligacao.wav "http://localhost:8000/auditorias?canal_atendente=1"
```

The response brings the `id`. The report is at `/auditorias/<id>/relatorio` and the data at `/auditorias/<id>`. The API has no
authentication: put some in front of it before exposing it.

### Speed

A 10.4 min call, on 4 cores:

| Installation | Total time |
|---|---|
| Prebuilt llama.cpp package, the one `uv` downloads | 1 min 49 s |
| llama.cpp built for the machine | 1 min 16 s |

In the second case, that is 9 s in the voice detector, 32 s in transcription and 36 s in the LLM. It is only worth it on a CPU
with AVX-512, and it needs a C++ compiler:

```bash
CMAKE_ARGS="-DGGML_NATIVE=ON" uv pip install --no-binary llama-cpp-python --reinstall-package llama-cpp-python llama-cpp-python==0.3.38
uv run auditor ligacao.wav --atendente 1
```

**The installation also affects the verdict.** The two round differently, and that moves the LLM's scores. The numbers in this
README are from the built version. On 6 tuning calls, 3 of the 48 LLM opinions changed from one to the other. If the decision
matters, redo the cutoffs on the machine that will run it, with `evals/calibrar.py`.

## Evaluate

```bash
uv run python evals/amostra.py
uv run python evals/transcrever.py limpo
uv run python evals/transcrever.py telefone teste
uv run python evals/wer.py teste telefone
uv run python evals/tempos.py teste telefone
uv run python evals/checklist.py regra teste telefone
uv run python evals/triagem.py llm teste telefone   # use teste2 instead of teste for the new calls
uv run python evals/portugues.py parakeet
uv run python evals/velocidade.py
uv run pytest
```

- 28 calls form the `dev` set, the only one used to write the rules and tune the cutoffs. None of its agents appears in the
  test sets.
- `teste2` is the 55 new calls. 49 of the 55 agents were already in `teste`, in other calls, because the dataset has almost no
  unused agents left.
- The measured numbers are in `evals/resultados/`.

### Guarding against regressions

Every pull request goes through two checks: `testes`, which runs the unit tests and ruff, and `portao`. The tests don't load
the models.

`portao` is [Portão de Qualidade](https://github.com/NebulozLTDA/portao-qualidade), a quality gate that compares the new rule
with the current one on the 28 tuning calls and blocks if it got worse. To run it before pushing:

```bash
uvx --from git+https://github.com/NebulozLTDA/portao-qualidade portao rodar --base origin/main
```

It sees drops of 3.6 points or more; smaller ones usually get through. It only watches the rule, reading human transcripts. A
change to transcription, timings or the LLM still needs the commands above, run by hand.

## Known limits

- **The checklist was only measured in English**, and the rule only reads English. I found no public recording of a Brazilian
  call center. In Portuguese, only transcription was tested, with sentences read aloud, which are easier than a call.
- **The labels are from AI, not from people.** Models read the human transcripts with the guide in `evals/CRITERIOS.md`. A
  second model redid 56 of the 111 test calls and agreed on 93% or more of each item. Both can be wrong in the same way.
- The calls are staged. Real customers talk over the agent, with noise and anger.
- Some items have few failures in the test (empathy 8, goodbye 7, next step 6). The total is more reliable than each item.
- A ninth item, "confirms understanding", was dropped before any measurement: the labelers said "yes" in 78 of 84 calls and
  didn't agree on the exceptions.
- The telephone is simulated. Packet loss and echo were left out.

## Data

[AppTek Call-Center Dialogues](https://huggingface.co/datasets/apptek-com/apptek_callcenter_dialogues) (CC BY-SA 4.0), which its
authors intend for evaluation, and [FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0). The only audio in this
repository is the one in the [demo](docs/LICENCA.md), built by `evals/demonstracao.py`. The demo and the image above show calls
from the first dataset and follow its license, as do the transcripts of 28 calls in [`evals/portao/`](evals/portao/LICENCA.md).

## License

The code is under the [MIT](LICENSE) license. It does not cover the AppTek calls, which follow CC BY-SA 4.0: the files in
[`docs/`](docs/LICENCA.md), the transcripts in [`evals/portao/`](evals/portao/LICENCA.md) and the lines quoted in the tests.
The models are downloaded separately and have their own licenses.
