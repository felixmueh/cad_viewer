# Domain Docs

## Before exploring

This repo uses a single-context layout.

- Read `GLOSSARY.md` at the repo root.
- Read ADRs in `docs/adr/` that touch the area being explored.

If these files do not exist, proceed silently. The `/domain-modeling` skill creates them lazily when terms or decisions are resolved.

## Use the glossary's vocabulary

When output names a domain concept, use the term defined in `GLOSSARY.md`, including in issue titles, proposals, hypotheses, and test names.

If a needed concept is absent, reconsider whether it belongs to the project's vocabulary or note the gap for `/domain-modeling`.

## Flag ADR conflicts

If a proposal contradicts an existing ADR, identify that ADR and explain why the decision should be reconsidered.
