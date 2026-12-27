# Rules, fixed before any answer was written (2026-12-27)
Question: does an AI give better advice with TOMO than without it?
- 20 tasks from a separate agent that saw only broad subject names.
- Solver: Sonnet, 4 agents per arm, 5 tasks each, same prompt apart from the TOMO paragraph. No web in either arm.
- Answers: at most 300 words, plus up to 4 recommended GitHub projects with licence.
- Judges: Opus and Sonnet. Blind, arms hidden, random order per task, the second judge sees the opposite order.
- Each judge scores correctness, usefulness, fit to constraints (1-5) and picks A, B or tie.
- Main result: a task is won when both judges prefer the same arm; otherwise it is a tie.
  TOMO helps if it wins at least 5 more tasks than it loses. The reverse means it harms. Anything else: no clear difference.
- Facts from GitHub: project exists, not archived, commit in the last 12 months, licence stated correctly.
- Cost: tokens and time of each arm.
- No task, answer or score is dropped or repeated because of its result.
