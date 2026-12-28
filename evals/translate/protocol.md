# Does `tomo translate` find the right words?

Written before the test data existed. The program and the entries were frozen in the commit before the results.

## Test 1: the right words

1. Another AI model (Claude Sonnet) writes 60 wishes in everyday words, 12 for each of five areas: graphics, lighting, camera, animation and website looks. It also writes 15 questions about something else. It does not see TOMO. The search phrases in TOMO were written by a different model (Claude Opus), so that both do not share one style.
2. `tomo translate` answers each one once. Nothing is changed afterwards.
3. Two separate judges (Claude Opus) see the wish and the words, without knowing where the words come from. For each wish they say whether the first word is right, whether any word is right, and which words are misleading.
4. A wish counts as right only when both judges agree.

An earlier set of 50 wishes was used to improve the translator. Its result is reported apart, because it proves little.

## Test 2: better results

1. The same writer makes 12 wishes for things that one still picture of a web page can show.
2. Two models (Claude Haiku and Claude Sonnet) build each as one HTML file, once from the plain wish and once from the prompt that TOMO made of it. The last sentence is the same: one HTML file, no outside files.
3. Headless Chrome takes one screenshot of each, with the same size and waiting time.
4. Two judges (Claude Opus) see each pair without names, once in each order. They choose the one that fits the wish better, or a tie. A side wins only when both judges choose it.

## Round 2

Also written before its data existed. Round 1 showed that wrong words make a result worse, and that TOMO was too sure of itself. Changes: a higher bar for a firm answer, only the best word or a whole look in the prompt, other words shown as "maybe also", no prompt without a clear match, and more words. Then the program was frozen again.

- Test 1 is repeated with 60 new wishes and 15 new unrelated questions from the same writer. A wish counts as *answered right* when TOMO is sure and both judges accept its first word, as *close* when a right word is only among the "maybe" words, and as *wrong* when TOMO is sure and the first word is not accepted by both.
- Test 2 is repeated with 20 new wishes. Each is about something plain or wrong-looking that should get a certain look, because that is what the translator is for. Only wishes with a firm answer are built, because TOMO now stays silent on the others. The number of silent ones is reported.
- There is no round 3 with the same claim. Later changes are described without a new score.

Whatever comes out is published in [docs/usefulness.md](../../docs/usefulness.md), also when TOMO loses.
