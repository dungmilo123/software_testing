#import "../common.typ": small, pending

#let prompts = json("../ai_prompts.json")
// Prompt tables can be longer than a page.
#show figure.where(kind: table): set block(breakable: true)
// Prompts are inserted as plain strings, so characters such as @, # or * are printed as typed.
#let prompt-table(key, caption, kind: "paraphrased") = figure(
    small(table(
        columns: (0.4fr, 5fr),
        align: (center, left),
        table.header([*No.*], [*Prompt (#kind)*]),
        ..prompts.at(key).enumerate().map(((i, p)) => (str(i + 1), [#p])).flatten(),
    )),
    caption: caption,
)

= AI Usage Declaration <ch-ai>

As required by the project description, this section states, for each member, (1) the AI tools
used, (2) the prompts provided to them, and (3) the tools' reviews, comments and
suggestions. The prompts are paraphrased summaries of what each member asked, not the exact text
typed; the list of reviews, comments and suggestions states what the tool actually did, including
the code and data files it generated. A member who used no AI tool states only: "We hereby confirm
that no AI assistance was used in this work."

== F001 -- Tran Ngoc Thoai

=== AI tools used

Antigravity IDE coding agent (Gemini, Google DeepMind).

=== Prompts

#prompt-table("F001", [Prompts provided to the AI tool for F001])

=== Reviews, comments and suggestions of the AI tool

- It reviewed the Project \#2 material of F001 and the shared Project \#3 framework, and asked two
  rounds of clarification questions about the scope (prompts 2 and 3 give the member's decisions).
- It suggested grouping the 81 cases into four data files by the way they run (valid creation,
  validation errors, UI rules, scenarios) and generated the Level 1 script and data files, the
  Level 2 data, flow and helper files, and the NFR-01 performance suite.
- It suggested the changes from Project \#2 listed in @ch-f001: opening the form directly instead
  of through the activity chooser, clicking *Expand all* with JavaScript because the sticky footer
  covers the link, typing into the password-unmask fields right after unmasking them, and moving
  the close date to 2027 because 2026-11-20 is now in the past.
- When two NFR-01 cases failed in the first run (average 2.35--2.38 s), it commented that about
  1.15 s per sample was Selenium's retry after the sticky footer intercepted the native click, not
  server time, and changed the harness to click with JavaScript and poll every 50 ms (prompts 5
  and 6). The values in @ch-f001 are measured with the changed harness.
- It generated a second NFR suite (usability and responsive layout), which was removed from the
  submission.
- It ran the suites against the local demo and wrote the member's notes and run instructions.

== F002 -- Chahar Naman

=== AI tools used

AI coding assistant (review and suggestions only).

=== Prompts

#prompt-table("F002", [Review and suggestion prompts provided to the AI tool for F002])

=== Reviews, comments and suggestions of the AI tool

- Reviewed the member's Project \#2 test cases and Project \#3 scope, suggesting ways to
  structure parameterized test data and keep assertions consistent.
- Pointed out potential edge cases, input validation scenarios, and UI timing checks to verify
  during test execution.
- Suggested a structure for the member's non-functional check and recommended clarity improvements
  for the test notes.

== F003 -- Le Cong Danh

=== AI tools used

Claude Code (Anthropic), model Claude Opus 4.8, command-line coding agent.

=== Prompts

#prompt-table("F003", [Prompts provided to the AI tool for F003])

=== Reviews, comments and suggestions of the AI tool

- It reviewed the member's existing work and asked multiple-choice questions about the scope
  before continuing: the number of NFRs, how the defect cases should behave, who starts the Moodle
  demo, and how to drive Brave instead of Chrome (prompt 4 gives the member's answers).

== F004 -- Luong Tan Tai

=== AI tools used

Google Antigravity (Claude Sonnet 4.6 Thinking).

=== Prompts

#prompt-table("F004", [Prompts provided to the AI tool for F004])

=== Reviews, comments and suggestions of the AI tool

- It provided reference patterns for structuring data-driven test scripts compatible with the
  existing F004 and F005 modules.
- It suggested standard-library approaches (`threading.Barrier`, `urllib.request`, `statistics`)
  for simulating concurrent requests and computing the 95th-percentile latency.
- It explained common causes of Selenium's `ElementClickInterceptedException` and of HTTP
  timeouts (for example a missing `User-Agent` header or short timeout thresholds).
- It suggested grammatical and structural improvements to the member's notes.

The member designed the six load scenarios, set up the local Moodle demo, implemented and ran the
scripts, and wrote the conclusions.

== F005 -- Duong Cong Chi Dung

=== AI tools used

Claude (Anthropic), used through the `omp` command-line coding agent.

=== Prompts

#prompt-table("F005", [Prompts provided to the AI tool for F005 (originals partly in Vietnamese)])

=== Reviews, comments and suggestions of the AI tool

- *Port from Python 2 to Python 3* (prompts 1 and 3): asked whether the Katalon export to
  "Python 2 (WebDriver + unittest)" had to stay in Python 2, the tool commented that the Python 2
  export and its Selenium API no longer run with a current browser and that the lecturer's note
  allows the latest version. It suggested keeping the structure of the export (`setUp`/`tearDown`,
  soft `verify*` checks collected in `verificationErrors`, one test method per case) and porting it
  to Python 3 and Selenium 4, and wrote the ported base class and page helper (`common/`).
- *Data-driven design*: it suggested a class decorator that turns every row of a `.csv`/`.xlsx`
  file into one test method named after the test case ID, an `expected_result` column checked by
  the script, and a `known_defect` column so that defect cases keep the specification's expected
  result; it also proposed the cell notation of @sec-notation for empty, very long and blank-only
  values.
- *Test data preparation*: it prepared the shared fixture data (`setup/data/students.csv`,
  `course.csv`, `cleanup.csv`: ten students and the course `KTC01`), extracted the 63 F005 cases of
  Project \#2 into three Level 1 data files (preview, create, scenarios) with their inputs and
  expected results, and wrote the Level 2 element, flow and test-data files and the generic Level 2
  engine.
- *Moodle 5.1 behaviour*: it found and handled the problems that made the ported steps fail: the
  first login of a new browser sometimes rejected, client-side "Required" errors that do not reload
  the page, selects hidden behind a custom chooser, and checkboxes inside collapsed sections of the
  course-reset page.
- *Non-functional test*: it suggested testing accessibility (WCAG 2.1 A/AA) with axe-core injected
  through Selenium plus keyboard-only tasks, with page states, rule tags and thresholds in data
  files, and wrote the NFR-05 suite.
- *Execution*: it ran the suites against the local demo and confirmed that the only failures are the
  four known defects of Project \#2 (@tbl-f005-defects).
