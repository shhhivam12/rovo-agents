# Rasa Mantle project — agent context

This directory is a **Rasa Mantle** agent.
Mantle is Rasa's LLM-native engine: you describe behaviour in natural language
(`agent.yml`, skills) instead of hand-authoring intents, stories, and rules.

## Project layout

- `agent.yml` — the agent definition: an `agent:` block (`language`, `persona`),
  an `orchestrator:` block (`model_group`, optional `max_prompt_tokens`), plus
  global `rules`.
- `integrations.yml` — model group definitions (provider, model, API key) and
  enabled channels (REST, Inspector). `orchestrator` only names a group.
- `skills/<name>/skill.md` — one skill per directory: YAML frontmatter (`name`,
  `description`) plus natural-language instructions. The starter project ships
  `view_transactions` (prose with `if:` scopes and a gated lookup tool) as a
  demo with mock tools.
- `skills/<name>/tools.py` — optional Python tools a skill can call, defined with
  the `@tool` decorator from `rasa.mantle.tools`.
- `skills/<name>/memory.yml` — optional skill-scoped memory fields (e.g. the
  selected account id used to gate lookup tools).
- `skills/<id>/` — built-in skills copied into the project next to your own.
  Edit a folder to change that skill (for example
  `skills/builtin_session_start/`).
- `responses.yml` — optional project responses. A same-named response here
  overrides an engine message. Skills may read `error_count` from system
  memory; that list lives in Rasa, not in a project file.
- `.env` — secret values (license key, API keys). Never commit this file.

## Build loop

Run these from the project directory, with the project's virtualenv on PATH:

```
rasa train             # validate and write an agent build into builds/
rasa inspect           # open the Inspector UI to chat with the agent
```

Re-run `rasa train` after editing `agent.yml` or any skill. Restart after
changing the models inside a group in `integrations.yml`.

Improve the agent by going round build, test, read the failures, fix at the
source, and test everything again. The steps are in
`/best-practices/overview#the-loop`.

## Coding-agent setup

The coding agents picked during `rasa init` (or later with `rasa tools init`)
get three things: the Mantle agent skills in their own skills directory (for
example `.claude/skills/`, `.cursor/skills/`, `.github/skills/` or
`.codex/skills/`), the `rasa-tools` MCP server in their MCP config, and the
Mantle documentation in `.rasa/docs/mantle/`. `.rasa/tools.yaml` records which
agents were set up; `rasa tools status` shows it. Read the installed skills
before adding or changing skills.

If none of this exists, the project was created without a coding agent. Run
`rasa tools init` in the project directory to set it up, then restart the
coding-agent session.

## The Rasa MCP server

Simulation and evaluation run through the `rasa-tools` MCP server, registered in
your coding agent's MCP config (for example `.mcp.json` for Claude Code or
`.cursor/mcp.json` for Cursor), with settings in `.rasa/tools.yaml`. The coding
agent's MCP client starts that server.

Test with scenarios: write them under `eval/scenarios/` and run them with the
`evaluate_agent` tool from the `rasa-tools` MCP server (see the
`mantle-simulating-evaluating` skill), rather than a hand-written chat script.
The tools may be hidden until you search for them by name.

If the `rasa-tools` tools are missing from your session, restart the
coding-agent session or reload MCP servers. If the config is missing, run
`rasa tools status`, then `rasa tools init` when it reports none.

## Before you finish

Before you call the agent done, answer each question by reading your own
project, and fix every "no":

1. Rules. Does every rule in the policy have a row in the
   rules table, with something other than prose enforcing it?
2. One question per tool. Does each tool answer exactly one question (is it
   possible, what would it cost, or do it), and keep no decision between calls
   except the stored quote?
3. Known values. Does every value the profile or a record already holds come
   from a field a tool wrote or from the system, never from the customer?
4. Reads. Count the reads in a test conversation with two requests. Is the
   customer's profile read once, each record once per call that checks or changes
   it, and does the confirm tool read nothing?
5. Numbers. Does every number the agent states, that the customer did not
   give, come from a tool?
6. Preferences. When the customer says how to choose ("the earliest", "the
   one with the most data"), does code make the choice, over every option the
   customer allowed?
7. One yes. Does every request that changes or creates a record ask for
   approval exactly once, after everything is known, and does the confirm tool
   carry out exactly the quote the customer saw?
8. Customer's terms. Do confirmations and answers name things the way the
   customer knows them, never by an internal id alone?
9. Refusals. Does every "no" come back as a failure with a fixed message,
   cover the whole request, and does nothing after it suggest a way around it?
10. Endings. Does every skill that changes something name every way it can
    end (done, refused, nothing to change, handed to a person) in `complete_when`,
    each written by a tool, while skills that only answer leave it out?
11. Transfers. Does a transfer happen only when a check tool found a case the
    policy hands to a person?
12. Small. Does every memory field, changed built-in skill and hook have a
    rule in the table that needs it, and does the agent still allow exactly what
    the policy allows?
13. Scenarios. Is there a scenario for every row of the
    scenarios table (`/best-practices/testing-and-reliability#scenarios-for-each-rule`),
    and did each pass 3 runs after your last change?

The questions come from `/best-practices/overview#before-you-finish`.

## Ground rules

- Reference secrets only as `${ENV_VAR}` (e.g. `${OPENAI_API_KEY}`); never inline
  raw keys into YAML.
- Do **not** create CALM v1 files here — no `domain.yml`, no `config.yml`, no
  `data/` NLU files. Mantle (`mantle`) does not use them.
- Keep each skill focused on one job; add a new `skills/<name>/` directory rather
  than overloading an existing skill.

## Documentation

The full Mantle documentation is bundled locally at `.rasa/docs/mantle/` when a
coding agent is set up; if it is missing, run `rasa tools init docs mantle`. It is
the single source of truth for syntax and behaviour — the installed skills teach
the common paths, this reference settles everything else.

### When to look it up

Read the page rather than guessing before you:

- write a `skill.md` frontmatter key you have not already seen in this project
- write a condition expression (`requires:`, `if:`, ordered-block step `complete_when:`, `next:`)
- write skill-level frontmatter `complete_when` (mapping with `condition:`, not a bare string)
- write an `agent.yml`, `integrations.yml`, `memory.yml`, or `responses.yml` key
- add a file or folder to the project
- explain a `rasa train` error
- answer any question about how Mantle works — concepts, runtime behaviour, what a
  config key does, what the framework guarantees

Before you author, read `/best-practices/overview` first, then every page under
`/best-practices/` in full, even when nothing about the syntax is in doubt. The
overview has the principles and says which lever fits which need. Authoring
means writing or rewriting a skill's `description` or body, a tool, or adding a
control lever (`tool_constraints`, an `if:` marker, an `utter:` trigger, a memory
validation tool, an ordered block, `complete_when`, a hook). List those pages from
the page index, then read each one with command 3 under "How to read it":

```bash
grep -n "(/best-practices/" .rasa/docs/mantle/llms.txt
```

`rasa train` validates syntax only. A description that routes to the wrong skill,
a rule left in prose that the agent must never get wrong, or a lever the skill did
not need, still trains cleanly and shows up only in conversations, so validation
will not catch what these pages cover. The
installed skills summarize parts of them; the summary does not replace the pages.

Mantle post-dates your training data. What you recall about "Rasa" is almost
certainly **CALM v1**, a different engine: flows, slots, `domain.yml`, intents,
and stories do not exist in Mantle. Do not answer from memory. State the
`Source:` path of any page you relied on, and if you answer without reading a page,
say so explicitly.

### How to read it

**Never read `llms-full.txt` in full — it is too large for one read.** Use:

```bash
# 1. Page index, one line per page (small — safe to read whole)
cat .rasa/docs/mantle/llms.txt

# 2. Find which page documents a term
grep -n "requires_confirmation" .rasa/docs/mantle/llms-full.txt

# 3. Read one whole page — change only the quoted path
awk -v p="Source: /reference/skill-md" \
  '$0==p{f=1;print;next} f&&/^Source: /{exit} f' .rasa/docs/mantle/llms-full.txt

# 4. Map line numbers to pages, to resolve a grep hit to its page
grep -n "^Source: " .rasa/docs/mantle/llms-full.txt
```

Command 3 stops before the next page's `Source:` line, so its output belongs to one
page only — the final line may be the following page's `#` heading, which you can
ignore. Match the path exactly: `/skills` and `/mantle/skills` are different pages.
Keep the awk program in single quotes — in double quotes the shell expands `$0`
before awk sees it, and the command then returns nothing instead of failing.

Each Mantle skill lists the pages relevant to its own topic under **Further
reading** — take the `Source:` path from there and pass it to command 3.

### The mantle-docs skill

The **mantle-docs** skill carries the same commands plus the full page index, and
is the right entry point when you do not already know which page you need:

- a question about Mantle that no other skill covers
- you know the term but not the page — it routes term to page in one step
- this project has no `AGENTS.md` (skills installed into an existing project), so
  these instructions are not loaded

### When the bundle is missing

Re-run `rasa tools init docs mantle`. Failing that, the same pages are online at
https://rasa-2f7eb63d.mintlify.site — `/llms.txt` and `/llms-full.txt`. Do not
answer from memory instead.
