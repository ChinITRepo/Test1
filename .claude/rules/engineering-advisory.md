# Independent engineering review guidance

This is a proposed supplementary project rule on the contributor's advisory branch. It is not an instruction from Deadwork1 to implement changes. Follow the owner's explicit task, CLAUDE.md and AGENTS.md; they define scope and design decisions. The owner may adopt or decline this guidance.

- When an authorized task touches multiplayer, performance, input, device compatibility, settings, persistence or offline updates, consult `docs/engineering-advisory.md` for existing findings and acceptance criteria. Read only the relevant entries.
- Check the current implementation and history before accepting a finding. Treat static hypotheses as unverified; distinguish correctness defects from design choices. If resolved independently, cite the commit rather than duplicate work.
- Prefer a bounded, behavior-preserving correction with baseline and regression evidence. Do not restructure unrelated code or add dependencies just to satisfy an advisory.
- Preserve offline single-player, existing saves and preferences, mobile/touch usability, accessibility and optional audio. Keep gameplay, balance, art and release decisions with Deadwork1.
- When proposing an improvement, include the exact source, impact, minimal remedy, trade-offs and acceptance tests. Report actual test results only.
- This file does not authorize code changes, commits, PRs, merges, publishing, or external actions. Follow the owner's existing Git rules and explicit authorization.
