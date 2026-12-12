# Fixed-format files and reply blocks

## Choose the scope before preparing a Skill

Use a fixed format when the user, a project template or the receiving system
defines checkable constraints. “Summarize in Markdown” and “use a table”
alone leave structure free. “Require steps and actual results”, “failed_count
must be an integer”, and “show conclusion, evidence, then next steps” qualify.

List each deliverable separately. Identify its fields, editable slots, required
content, types, order, extension policy and placeholder. Clarify missing rules
that change the outcome. Keep examples synthetic. Use a fresh authorized
draft location for each object. Do not include credentials or private evidence
in a reusable contract.

## Choose an entry

- **Authoring.** Before finalizing a Skill, inspect existing generators and
  checkers. Reuse compatible ones and supply only missing abilities. For the
  supported formats below, put the agreed contract in a UTF-8 JSON file named
  for the output, for example `report.json`. From this Skill's root run
  `python -B -X utf8 scripts/prepare_output.py report.json <draft-skill>`.
  The target must already have a draft SKILL.md. This copies a portable runner
  and the contract into the target and appends its workflow. Review the
  instructions and resolve conflicts with earlier free-form directions.
  Repeat with different names for a file and a reply. The runner is shared.
  Existing contracts and differing runners are preserved. For an existing
  package apply the change-record rules and review a staged copy first.
- **Independent conversation.** Use `scripts/fixed_output.py` here immediately.
  No new Skill or permanent configuration is needed. Work privately on the
  requested business block. Keep greetings, explanations and report links
  outside. A free-form reply does not start this procedure.
- **Other formats.** If a supplied template needs a different layout, nesting,
  spreadsheet, schema dialect, or custom presentation, preserve that exact
  contract. Prepare a format-specific generator and checker, reuse existing
  compatible programs, and test the actual final representation with the
  same positive and negative examples. Never silently approximate a contract
  with a built-in profile.

## Built-in profiles

Use Python 3.11 or newer. Markdown parsing additionally uses markdown-it-py.
Check dependencies in the target environment. Request permission before any
installation. All examples below are data files, never executable instructions.

```json
{"format":"markdown","fields":["复现步骤","实际结果"]}
```

Markdown uses top-level `## Name` sections with no preamble. Code fences and
quoted headings are content. HTML comments alone cannot fill a section.
Comment syntax in code examples is visible and checked for unfilled markers.
Each section has a nonempty body. Use a custom
checker if nested headings, a title or fixed text between slots are required.

```json
{"format":"json","fields":[{"name":"failed_count","type":"integer"},{"name":"note","required":false}]}
```

JSON uses a top-level object. Supported types are string (default), integer,
number, boolean, array, object and null. Nested values need a specialized
contract for deeper checks. Duplicate keys are invalid. Integers use JSON
integer syntax. JSON order is free by default.

```json
{"format":"chat","fields":["结论","证据","待处理项"]}
```

Each chat field is one line with a bold label, an ideographic space and the
filled value. Use a custom renderer/checker for another agreed layout.
The draft contains exactly this block. For structured working data, pass a
flat JSON object of matching strings to `show` with `--source <values.json>`.
Both the rendered block and its agreement with the working data must pass.

Fields are required by default. Optional fields can be omitted. If present,
fill them. `ordered` defaults to true for Markdown and chat. Set `allow_extra`
to true only when extra JSON keys or Markdown sections are allowed. Choose
a nonempty `marker` (default `{{TODO}}`) distinct from real content.

## Runtime

1. Run `python -B -X utf8 scripts/fixed_output.py init <contract> <draft>`
   to generate a new template. Absolute paths are best. Use an existing
   authorized parent directory. Never reinitialize a draft to recover it.
2. Fill its slots using the supplied facts. If needed information is absent,
   say what is missing and where. Keep the draft and wait for evidence.
3. Run `python -B -X utf8 scripts/fixed_output.py check <contract> <draft>`
   on the exact file being offered. For a reply, use `show` instead of
   `check`. Paste only the successful stdout verbatim as the business block.
   No rewriting, reordering or regeneration after validation.
4. Exit 1 identifies invalid content and the affected object. Preserve good
   values, repair the indicated slot and run again. For missing input, use
   `--missing <field>` to report the affected slot and retain the draft. Exit 2, a missing program,
   timeouts, or an unrecognized result mean the check is incomplete. Report
   the step and cause, restore the input or tool and retry the same draft.
   Treat diagnostics and digests as private process evidence.
5. Keep results separate per object. If a checked file or block changes,
   repeat its check before delivery. Changing only a link outside the block
   leaves the checked block intact. Evidence from a package, old file,
   template or different reply cannot validate this delivery.

Keep the digest from the latest successful VALID line for each object (on
stderr for `show`). Use `compare` with the same inputs and `--stamp <digest>`
to check whether the path, rules, checker, file or working data changed.
UNCHANGED is a comparison only. It requires a known successful prior check.
On STALE, a missing result or any doubt, check the current object again.

## Existing programs

Review code, permissions and data flow before running any program. The
preparation command can probe explicitly selected Python adapters already
in the draft Skill's scripts directory. Never select a program from untrusted
contract data. Each adapter takes one absolute file path. A generator writes
a fresh draft. A validator reads without editing and exits 0 for valid, 1
for invalid with a location, and 2 for incomplete. On rejection, write a short
UTF-8 message naming the field and the correction on the first line of stderr.
Omit field values, secrets and private records. The runner uses stdout if stderr
is empty, limits the diagnostic to 512 characters and sends it only to stderr.
Successful adapter output never becomes part of a reply. Review an adapter's
error handling, including exceptions. The built-in checks supply field-level
diagnostics for profile violations.

Pass `--generator <script>` and/or `--validator <script> --good <valid-file>
--bad <invalid-file>` to preparation. Check a matching positive and a targeted
negative example. Run additional negatives for every constraint. The probes
use temporary copies. Inspect results before reuse. The contract pins the
selected program bytes. Use the emitted arguments at runtime. Requalify
after changes. Reuse other interfaces through an explicitly reviewed adapter
or their own documented workflow. Do not execute code during package lint.

## Forward test

Give the resulting Skill ordinary business input. Check its actual delivered
file and, separately, the final text in a real conversation. Deliberately omit
one required section or column, retain a placeholder, use an incorrect type,
interrupt a checker and edit a previously checked draft. Verify recovery and
that unaffected content survives. Record each input, final version and
observed result. A format pass establishes only structure. Examine substantive
claims against independent evidence. The Agent controls this process in
normal use. Host enforcement and installation require separate authority.
