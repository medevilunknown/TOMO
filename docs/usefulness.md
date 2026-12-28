# Does an AI do better work with TOMO?

Three tests, and none shows better results. TOMO is good at one thing that was measured: it finds the professional word for something described in everyday words. Prompts made from those words did not lead to better pictures. Plans from TOMO made no measurable difference to finished work. In an older test, searching TOMO made written advice worse.

## Test 3: everyday words to professional words

On 2026-12-28, `tomo translate` was tested twice. After the first round it was improved, frozen again and tested on new wishes.

**Finding the word works.** Another AI wrote 60 wishes such as "the menu items all show up at once, I'd like them one after another". Two judges checked the words without knowing where they came from.

| 60 new wishes in each round | Round 1 | Round 2 |
|---|---:|---:|
| Firm answer, and the first word is right | 42 | **37** |
| Not sure, but the right word is offered as a question | not possible yet | **11** |
| Right word somewhere in the answer | 45 | **49** |
| Firm answer with a wrong first word | 14 | **6** |
| Firm answer to one of 15 unrelated questions | 4 | **1** |

In round 1 half of all words were beside the point, so round 2 shows fewer words and asks when it is not sure. It is weakest for website behaviour, with 7 of 12.

**The finished prompt did not help.** Claude Haiku and Claude Sonnet drew scenes and pages as code, once from the plain wish and once from the prompt that TOMO made of it. Two judges compared the pictures.

| Pictures judged better by both judges | Plain wish | TOMO prompt | Split |
|---|---:|---:|---:|
| Round 1, 22 pairs | **13** | 5 | 4 |
| Round 2, 20 pairs, only firm answers | **10** | 6 | 4 |

In round 2, prompts with a whole list of techniques did worst (2 against 8). Prompts with one word did not (4 against 2). This split was made afterwards and is small, so it is only a hint.

**What this means**
- Use `tomo translate` to learn what something is called, so that you can search for it, ask for it or talk to a professional.
- If you can already describe the picture you want, your own description does as well or better.

**Limits:** all writers, workers and judges were Claude models. The pictures were drawn with code. Image tools, video tools and game engines were not tested, and neither were real beginners. Both rounds had the same writer, and common faults such as sliding feet appear in more than one set. The pictures themselves are not stored.

Rules, wishes, prompts and verdicts are in [evals/translate](../evals/translate).

## Test 2: finished work with a TOMO plan

**No clear difference.** On 2026-12-28, Claude Haiku and Claude Sonnet did 24 tasks in three ways: with the request only, with one general paragraph about planning and checking, and with a TOMO plan. Each score is the share of eight checks that the work passed.

| All 24 tasks | Request only | General advice | TOMO |
|---|---:|---:|---:|
| Claude Haiku | 93.5% | 93.2% | 94.0% |
| Claude Sonnet | 98.2% | 96.6% | 98.2% |

With TOMO the work passed 0.3 points more checks than with the request only. The 90% interval goes from -0.8 to +1.6. The line for a real difference, fixed beforehand, was 5 points.

**TOMO rarely had a plan.** It offered one in 15 of 48 cases. In the others it said to work without it, and the plain answer counted. So those 15 cases were done three times in each way:

| Only the 15 cases with a plan | Request only | General advice | TOMO |
|---|---:|---:|---:|
| Checks passed | 93.6% | 94.4% | 93.2% |
| Average length in words | 490 | 512 | 560 |

Averaged per task, TOMO was 0.5 points behind the request only (90% interval -2.5 to +1.4). Of 45 comparisons, both judges put the TOMO answer higher in 18 and the plain one in 15. They disagreed on 12.

**What this means**
- These models already do such tasks well, so a plan could add little. The test cannot show whether plans help with harder work.
- TOMO did no measurable harm here, but the answers with a plan were about 14% longer.
- In a few cases a plan seemed to help or hurt. With so few tries, that can be chance.

**How it was done:** a separate AI wrote the tasks and checks without seeing TOMO. Rules, tasks, checks and plans were stored before the first verdict. Claude Opus and Claude Sonnet judged separately and did not know which way an answer was made. They agreed on 99% of the marks. The second part was added after it was clear how few plans there were, but before any verdict. The AI got the full text of each helper, which favours TOMO.

**Limits:** all writers, workers and judges were Claude models, and the judges may share blind spots. The tasks were written work in one answer, without files, tools, research or people. Smaller models, long projects and beginners who read TOMO themselves were not tested.

Everything is in [evals/plans](../evals/plans). See the numbers again with `python3 evals/plans/run.py report`.

## Test 1: written advice with a TOMO search

**TOMO lost.** On 2026-12-27, the same model answered 20 requests with and without TOMO. The answers without TOMO were preferred more often.

| Result | Tasks |
|---|---:|
| Better without TOMO | **11** |
| Better with TOMO | **6** |
| No agreed winner | 3 |

A difference of five tasks was fixed beforehand as the line for a real difference, so by our own rule TOMO made the answers worse. The test is small: a gap this large, in either direction, would appear by chance in about one of three such tests.

### How it was done

- A separate AI agent wrote the 20 tasks. It knew only broad subject names.
- Claude Sonnet answered all tasks twice, in groups of five. Nobody could use the web.
- Claude Opus and Claude Sonnet compared the answers without knowing which was which. Each saw them in the opposite order. A win needs both judges. They agreed on 18 of 20 tasks.
- The rules were written before the first answer. No task or answer was dropped or repeated.

| Average, 1 to 5 | Without | With |
|---|---:|---:|
| Correct | 4.90 | 4.83 |
| Useful | 4.60 | 4.35 |
| Fits the limits of the person | 4.90 | 4.95 |

| Facts and cost | Without | With |
|---|---:|---:|
| Projects recommended | 65 | 53 |
| Projects that do not exist | 0 | 0 |
| Archived projects | 1 | 1 |
| No change in 12 months | 3 | 3 |
| Tokens, all four agents | 306,757 | 341,475 |
| Average time of an agent | 37 s | 43 s |

The token counts include a large fixed part for starting each agent.

### Why

- **TOMO often had no clear answer.** The first search gave a strong match for 3 of 20 tasks. For 2 tasks it found nothing.
- **The model already knew the common tools.** Without TOMO it named 25 projects that are in TOMO. With TOMO it named 21.
- **A strong match did not decide it.** Of the 3 tasks with one, the answer with TOMO won 1.
- **Gaps:** wildlife cameras, password managers and long-range radio, among others.

### What this does not show

The test measured written advice from a strong model. It did not measure finished code, smaller models, newer projects that a model cannot know, or people who search by themselves. The judges were AI models, one of them the same model that wrote the answers. One run per task cannot show how much answers vary.

All tasks, answers, verdicts and rules are in [evals/usefulness](../evals/usefulness/).
