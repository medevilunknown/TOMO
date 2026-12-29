# One question per scene

Identify the mistake a reader could make. For example, someone sees a green check in a report and assumes the program ran. Put the visible report next to the missing run record. The contrast is the lesson.

1. Write a scene brief with the question, claim ID, anchor in the material, literal operation, visual action, annotation, boundary of the analogy and alt text. Drop a scene if prose works better.
2. Pick a form. Use stacked layers for containment, paired snapshots for change, a branching path for decisions, a timeline for execution or an object performing a single operation for an analogy. Keep positions stable across comparisons. Use one focal action and at most three short callouts in a brief scene.
3. Choose medium, aspect ratio, language, contrast, density and optional original character. A character should reveal an operation. For example, TOMO's tiger inspects a receipt while the mammoth holds the unopened test device. Label this an analogy. No character is needed for literal code diagrams.
4. Use verb labels and redundant cues. Solid edges show directly supported relationships. A dashed note with the word “inferred” marks uncertainty. Use shapes and text in addition to colour. Place labels outside generated art so spelling, coordinates and translations remain editable. Provide a reading order and alt text.
5. Render one optional illustration at a time when the user requests it and the host supports it. Without an image tool return the brief and a Markdown diagram. Compare each finished scene with the source, check cropped labels, arrow direction, small-screen readability and whether the metaphor implies an unsupported action. Reject or revise a misleading image.

## REVIM handoff

REVIM owns the map. TOMO supplies the reading order, explanations and prediction questions. Use the [documented tools](https://github.com/medevilunknown/revim/blob/main/docs/EXTENDING.md#connect-an-agent) only when enabled. Inspect the host's advertised schemas.

- Start with revim_overview and record the map revision separately from the Git revision. Use revim_find and revim_node to identify parts. Check revim_users for possible impact and revim_memory for recorded decisions when available. Confirm claims against the source. Missing language coverage means unknown.
- For an interactive editor walkthrough, offer revim_show using the installed tool's schema and current IDs. Respect local permissions. Do not edit or refresh the map to make it fit a lesson.
- For offline use, pair a REVIM 1.0 snapshot with a separate JSON lesson. The optional viewer lives in REVIM under docs/illustrated-lessons.html on the illustrated lessons branch. Ordinary Markdown works without REVIM. Never generate fake map IDs or silently accept a stale pairing.

### tomo.lesson/1

For this optional export include the exact project name, a SHA-256 digest of the original map bytes (calculate locally), and an ordered list of steps. Each step pins one existing relationship by ID, source, target and kind. Use only a confirmed edge with evidence. Keep inferred, proposed or unknown relationships in the written gaps. Include a source citation and an answer a learner can reveal. Example shape below uses placeholders. See the REVIM demo for a complete pair.

```json
{
  "format": "tomo.lesson/1",
  "project": "<map project.name>",
  "mapSha256": "<64 lowercase hex characters>",
  "steps": [{
    "edge": "<relationship ID>",
    "source": "<source ID>",
    "target": "<target ID>",
    "kind": "imports",
    "claim": "<one source-backed statement>",
    "citation": "<revision and location>",
    "question": "<prediction>",
    "answer": "<answer and limit>"
  }]
}
```

The digest detects mismatches. It does not authenticate authors or verify claims. A source link establishes a place to check. Review evidence text before teaching or sharing.

## Reference study

[Ian Xiaohei Illustrations](https://github.com/helloianneo/ian-xiaohei-illustrations) by Ian, © 2026 Ian, [MIT](https://github.com/helloianneo/ian-xiaohei-illustrations/blob/main/LICENSE), [notice](https://github.com/helloianneo/ian-xiaohei-illustrations/blob/main/NOTICE.md), inspired the editorial approach. This is an independent implementation. No upstream artwork, mascot, source or templates are included.

The upstream agent manifest exposes a Chinese article skill. Its main instructions select passages where the reader's mental model changes. Separate references guide character actions, composition, generation, editing and quality review. A shot list precedes individual PNGs. Blank space and black contours carry the scene. Orange indicates motion, red calls attention to an issue and blue gives context. The recurring worker makes an abstract action concrete. The prompt examples also cover local repairs.

That approach supports recognition and selective attention. It relies on an image-capable host and visual inspection. A memorable metaphor cannot establish a dependency, a rendered word can be wrong and a raster image loses the link to its source. Keep the factual map editable, pair each annotation with a locator, separate map revisions and assess whether readers can predict a new case. Preserve the user's own visual identity.
