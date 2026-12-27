# Does an AI do better work with TOMO?

**Not in our first test.** On 2026-12-27, the same model answered 20 requests with and without TOMO. The answers without TOMO were preferred more often.

| Result | Tasks |
|---|---:|
| Better without TOMO | **11** |
| Better with TOMO | **6** |
| No agreed winner | 3 |

A difference of five tasks was fixed beforehand as the line for a real difference, so by our own rule TOMO made the answers worse. The test is small: a gap this large, in either direction, would appear by chance in about one of three such tests.

## How it was done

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

## Why

- **TOMO often had no clear answer.** The first search gave a strong match for 3 of 20 tasks. For 2 tasks it found nothing.
- **The model already knew the common tools.** Without TOMO it named 25 projects that are in TOMO. With TOMO it named 21.
- **A strong match did not decide it.** Of the 3 tasks with one, the answer with TOMO won 1.
- **Gaps:** wildlife cameras, password managers and long-range radio, among others.

## What this does not show

The test measured written advice from a strong model. It did not measure finished code, smaller models, newer projects that a model cannot know, or people who search by themselves. The judges were AI models, one of them the same model that wrote the answers. One run per task cannot show how much answers vary.

All tasks, answers, verdicts and rules are in [evals/usefulness](../evals/usefulness/).
