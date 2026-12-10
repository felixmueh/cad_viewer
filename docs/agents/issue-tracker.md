# Issue tracker: Local Markdown

Issues and specs for this repo live as Markdown files in `.scratch/`.

## Conventions

- One feature per directory: `.scratch/<feature-slug>/`.
- The spec is `.scratch/<feature-slug>/spec.md`.
- Implementation issues are one file per ticket at `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01`.
- Record issue state in a `Status:` line near the top.
- Append comments and conversation history under a `## Comments` heading.

## When a skill says "publish to the issue tracker"

Create the appropriate spec or issue file at the path defined above, creating directories as needed.

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. Resolve issue numbers within the relevant feature directory.

## Wayfinding operations

Used by `/wayfinder`. The map is a file with one child file per ticket.

- Map: `.scratch/<effort>/map.md`, containing Notes, Decisions-so-far, and Fog.
- Child ticket: `.scratch/<effort>/issues/NN-<slug>.md`, numbered from `01`, with the question in the body.
- Type: a `Type:` line records `research`, `prototype`, `grilling`, or `task`.
- Status: a `Status:` line records `open`, `claimed`, or `resolved`.
- Blocking: a `Blocked by: NN, NN` line lists dependencies. A ticket is unblocked when every listed ticket is resolved.
- Frontier: scan for open, unblocked tickets; lowest number wins.
- Claim: set `Status: claimed` and save before starting work.
- Resolve: append the answer under `## Answer`, set `Status: resolved`, then append a gist and link to Decisions-so-far in the map.
