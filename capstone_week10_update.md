# Capstone Week 10 Update — Vibe-Coded Component Integration

**Name:** Deborah Omae
**Week:** 10

> Note: fill in the bracketed sections below with the specifics of your
> actual Capstone project — I don't have details on it, so this is a
> ready-to-fill structure rather than invented content.

## 1. How did AI accelerate my Capstone development this week?

This week I used Claude to build and integrate **[name the specific
component you added, e.g., "an automated data-validation module"]** into
my Capstone project. Instead of writing the validation/automation logic
from scratch, I described the operational requirement in plain language and
had Claude generate the initial implementation, which I then reviewed,
tested against real project data, and refined.

Concretely, AI accelerated the work by:
- Generating a working first draft of the core logic in minutes instead of
  hours, which I then adapted to my Capstone's actual data schema.
- Producing the configuration/validation structure (e.g., YAML config,
  `.env` handling) so thresholds and secrets didn't need to be hardcoded.
- Helping me debug edge cases quickly by describing the failure and letting
  the assistant suggest fixes, rather than manually tracing through code.
- Drafting documentation (README, prompt log) alongside the code, which
  would normally be the part I'd skip or rush.

**Estimated time saved:** [e.g., "what would have taken ~4-5 hours of
scripting and debugging took about 1 hour, most of which was spent
reviewing and adapting the AI's output to my project's real data."]

## 2. What specific feature did you build using Vibe Coding?

[Describe the specific feature you integrated into the Capstone repo this
week — e.g., "An automated ops data validation and alerting module (adapted
from my week10_ops_tool) that checks incoming [project data type] for
missing values, out-of-range figures, and staleness before it feeds into
the Capstone's main pipeline/dashboard."]

Where it lives in the repo: `[path in your Capstone repo, e.g.,
/capstone-repo/automation/ops_data_guardian.py]`

## 3. What was one challenge you faced in prompting the AI, and how did you overcome it?

One recurring challenge with vibe coding is that early prompts tend to be
too broad, producing code that "looks right" but doesn't match the actual
shape of my project's data or requirements (e.g., generic column names,
generic thresholds, or assumptions about file structure that didn't hold
for my Capstone dataset).

**How I overcame it:** I broke the task into smaller, scoped prompts instead
of one large one — first asking for the core logic, then a separate prompt
to externalize configuration, then a separate prompt for the security/secrets
handling, and finally a prompt to generate demo data and verify the output.
Reviewing and running the code after each scoped prompt (rather than after
one giant generation) made it much easier to catch mismatches early and
correct them with a targeted follow-up prompt instead of a full rewrite.

[If you had a different specific challenge with your actual Capstone
project, replace this section with what actually happened — e.g., a
specific bug, a misunderstanding about your data schema, or an API
integration issue — and how you resolved it through iterative prompting.]

## Links

- Week 10 Ops Tool repo: `[your GitHub link to week10_ops_tool]`
- Capstone repo (updated): `[your GitHub link to Capstone repo]`
- Prompt log for this integration: `PROMPTS.md` in `week10_ops_tool`
  (or a new prompt log added to the Capstone repo, if you kept them separate)
