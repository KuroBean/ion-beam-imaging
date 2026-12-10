# Kensuke's writing preferences (from the final-report v1 → v2 hand edits, 2026-12-09)

Notes for any chat that drafts writing for this project (reports, papers, slides, captions). Each item comes from an edit the author made by hand to a Claude draft. The quoted examples show the draft text first and the author's version after the arrow. The edits were light, so these are tendencies rather than hard rules, except where marked **always**.

## Vocabulary
- **Always say "electrode(s)", never "plate(s)"**, including in captions and figure text. The author changed every occurrence, and an earlier deck commit made the same change.
- Use American spelling: "judgment", not "judgement".
- Avoid jargon and lab shorthand when a plain phrase exists.
  - "we compare arms in 2D" → "we compare optimization performance in 2D"
  - "hides B0" → "hides B0 results"
- Say which thing you mean every time.
  - "run 7A" → "agentic run 7A"
  - "the checker" → "the checker algorithm"
  - "space" → "design space"
  - "lens stack" → "focusing lens stack"
- Prefer precise verbs, even if longer.
  - "is" → "consists of"
  - "needs" → "requires"
  - "flag" → "were due to"

## Say what a number means
- Name the quantity that improved.
  - "56× finer" → "56× finer in resolution"
  - "(2.2×, Fig. 4)" → "(2.2× resolution, Fig. 4)"
- Give the physical reason for a threshold or criterion.
  - "above 1.6×10⁵ m/s" → "above 1.6×10⁵ m/s (necessary velocity to trigger MCP detection)"
- Captions state the consequence, not only what is shown.
  - "removed seven electrodes and both deflector pairs" → "…, which led to a larger MCP image and higher resolution"
  - "run 7B kept all nine" → "…and yielded comparable resolution to the baseline"

## State the purpose before the result
- Open each experiment with what it is meant to test, then describe the setup and results.
  - "Test 1 (runs 5a and 5b) is meant to evaluate how much the agentic loop can improve beam resolution on the position and voltage configuration set by the baseline."
  - "Test 2 is meant to be a more direct comparison of optimization performance between the baseline only and the agentic loop."
- Point out the key design choice of an experiment.
  - "…and most importantly, hides B0 results from the agents."
- End an argument with an explicit "so what" sentence that ties it back to the thesis.
  - "As such, an agentic loop holds potential in making these discrete design choices for more efficient optimization, informed by qualitative physical reasoning."

## Core framing: discrete vs continuous
- The thesis is that the agents make the **discrete design choices** (which electrodes, where, how wired) and the Bayesian optimizer tunes the **continuous variables** (position, voltage). The author rewrote both the Introduction and the Conclusion to say this explicitly.
  - "lets language-model agents choose that structure while a Bayesian optimizer tunes it" → "make discrete design choices while a Bayesian optimizer tunes continuous variables such as position and voltage"
- Keep the agents' value tied to qualitative physical reasoning, and to the goal of better beam resolution.

## Calibrated claims
Soften absolutes, and say where an uncertainty number comes from.
- "never by a language model" → "not by a language model"
- "failures … pass silently" → "failures … can pass"
- "where δθ is 4–6.5× optimistic" → "where δθ may be 4–6.5× optimistic in resolution according to comparisons with the more expensive 3D COMSOL simulations"
- "its answers are direct hardware guidance" → "the results revealed insightful hardware design choices"
- Drop unverified qualitative adjectives: "a gently diverging beam" → "a diverging beam".

## No rhetorical flourishes; concrete technical analogies are fine
- Cut vague analogies and dismissive asides.
  - Removed "much like a physicist's next experiment" and replaced it with a literal summary: "At each step, the planner agent tested hypotheses based on its qualitative physical reasoning to improve the design for beam resolution."
  - Removed "so the optimizer is a tool" and "a single prompt never sees the simulations".
- Analogies to named technical methods are welcome when they propose something concrete. The author added: ask the planner every 10 rounds to test a radically different or random design choice, "similar to what the Metropolis-Hastings algorithm does in MCMC optimization."

## Sentence and paragraph style
- Write captions in full sentences, not "label: meaning" shorthand.
  - "dashed blue line: B0's final best" → "the dashed blue line is B0's final best"
- Use a comma after an introductory phrase: "In Lab Report 3, it blocked…"
- Describe finished experiments in the past tense: "early structural choices decided which part of the design space the rest of the budget explored."
- Give a distinct idea its own paragraph. The author split the planner-reasoning evidence out of the Impact paragraph.
- Add short parentheticals that explain why something is designed the way it is.
  - "With a fresh context (uninfluenced by the planner's reasoning context), it reads…"

## Content preferences
- **Describe the author's own role accurately.** The human sets up the *initial* structural 3D geometry in the COMSOL GUI.
  - "make structural 3D geometry changes in the COMSOL interface" → "set up the initial structural 3D geometry in the COMSOL interface"
  - The author removed "3D geometry changes still need the author" from Limitations.
- Next steps should be concrete and actionable, with a proposed mechanism, not just "run more seeds".
  - "run several seeds per arm" → "run several agentic runs with the same initial configuration to characterize the stochasticity of the agents' choice", plus the MCMC-style exploration idea.
- Keep each results paragraph focused on its own test. The author cut the run-5b η ≥ 0.98 aside from the Test 2 paragraph.
- Stochasticity (runs 7A vs 7B) stays an honest, prominent limitation.
- Credit the planner's physical reasoning "within reasonable limits".

## Left unchanged (so the draft defaults are acceptable)
- Abstract, title, Table I, the component-by-component System Design structure ("why needed / what breaks without it"), and the ghost-ion section.
- Numbers and units with `~`, × and ° formatting; semicolons to join closely related clauses.
- From the slide style guide (separate source): no em dashes, no italics or underline for emphasis.
