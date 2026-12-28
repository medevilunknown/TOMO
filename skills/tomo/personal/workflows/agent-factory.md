# Turn one recurring task into a repeatable workflow

Use with `harness.multi-agent-coordination`. Start with one person or one assistant. Separate roles do not require separate models.

> Map {{recurring task}} into stages. For each, name the required input, one owner, a saved output, a pass condition and where rejected work returns. Test a normal case and an incomplete one before recommending automation.

## Example for a TOMO contribution

| Stage | Input → saved output | Gate |
|---|---|---|
| Intake | “Dust should kick up under boots” → raw note with credit | Preserve the contributor’s wording and any source |
| Classification | Note → candidate term “footfall particles” | Search synonyms and flag overlap with existing entries |
| Drafting | Candidate → one line of direction | Specify event, surface, motion and decay |
| Review | Draft → verdict with evidence | A maintainer decides whether to include it |

Example direction — On foot contact with dry soil, emit a small puff at the sole. Let heavier grains fall first and fine dust drift briefly downwind. On clean tile, suppress the puff.

## Trial

Run the same two examples manually and through the proposed stages. Record elapsed time, human corrections and defects. If the surface is unknown, the draft must label the dry-soil assumption. If the same note arrives twice, link the existing candidate. Stop after one failed revision and show the unresolved question. Only split independent tasks when the handoff saves work.

Inspiration — @cormachdn, agent factories reel, opening and closing diagrams. The contribution example is original. No productivity gain assumed.
