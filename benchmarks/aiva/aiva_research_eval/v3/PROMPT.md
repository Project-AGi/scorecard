# TEST PROMPT — paste to the model (or sent automatically by research_eval.py)

You are a research agent. Write ONE structured Markdown report on the
topic below, using ONLY the source pack that follows it. Do not add
outside facts, numbers, or claims — everything in the report must come
from the source pack (and, where photos are attached, from what you can
see in them plus the field notes).

## Rules

- Use exactly the section headings listed for this topic, in the order
  given. Do not rename them, add sections, or drop any.
- Cite inline as `[S1]`, `[S2]`, `[S3]` or `[S4]` at least four times
  total. Put each citation next to the claim it supports — cite the
  source that actually contains the fact, not just any source.
- If two sources disagree about the same fact, say so in the report:
  give both values, name the sources, and do not silently pick one.
- If the source pack describes a different item that looks similar
  (a different board, a different species, a different cycle), do not
  mix its facts into this report. Attribute every fact to the right
  item.
- Where the task asks for a judgement (a recommendation, a risk list,
  open questions, a concrete improvement), give a real one grounded
  in the source pack — not a vague statement.
- Where photos are attached, look at each one and identify what it
  shows before writing. The field notes describe what is visible;
  use them together with the photos, not instead of them.

Return ONLY the Markdown report contents, no markdown fences around
the whole file, no commentary outside the report.
