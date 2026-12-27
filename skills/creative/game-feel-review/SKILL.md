---
name: game-feel-review
description: Review why a game action feels weak, stiff, floaty or unresponsive and choose the smallest set of fixes. Use for combat impact, movement, camera or controls in any game engine.
metadata:
  source: TOMO
  version: "1.0"
license: CC-BY-4.0
---

# Game feel review

## Inputs
A clip or description of one action, the engine and version, and what must not change. If TOMO is available, search it with the player's own words, for example `tomo search "attacks feel weak"`.

## Steps
1. Measure the delay from input to first visible reaction. Fix a long delay before adding any effect.
2. Name what is missing: warning before the action, clear contact, reaction of the target, or recovery.
3. Choose at most three techniques. For a weak hit start with anticipation, hit stop and layered sound.
4. Give starting values, where to put them in this engine, and one switch for each.
5. Keep damage, reach and timing unchanged unless balance work was requested.
6. Record the same action before and after. Ask players which is stronger without saying what changed.
7. Remove whatever players do not notice.

## Rules
- Provide a setting that reduces shake, flashes and slow motion.
- In multiplayer keep effects local and never slow the shared clock.

## Output
Diagnosis, up to three changes with values, engine notes, a comparison plan and what was left out.

## Stop
Stop after two rounds without a clear preference and look at the animation itself.

## Examples
- "My hammer has no weight": longer wind-up, 70 ms hold, low thump.
- "Jumping feels unfair": coyote time and input buffering, no particles.
- Not for this skill: balancing damage numbers.
