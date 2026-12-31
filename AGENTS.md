# Agent instructions

## Workflow
- Execute only explicitly authorized tasks. For a batch explicitly assigned by the owner, follow EXECUTION_POLICY.md and resume from HANDOFF.md. Read PROJECT_SCOPE.md, PROGRESS.md and relevant sections of IMPLEMENTATION_PLAN.md and VALIDATION.md first.
- Inspect git status before editing; preserve unrelated user changes. Read only relevant files; avoid scanning large raw datasets or regenerating unrelated outputs.
- Use minimal dependencies, small samples for initial checks, and bounded processing. Do not start long downloads, installations, expensive training, or external services without approval.
- Advance within an explicitly authorized batch after internal gates pass. Stop at a documented blocker or the batch boundary. Only the owner or external reviewer can approve a milestone.
- Do not commit, push, merge, publish, or change repository visibility without explicit owner approval. Never delete raw data or overwrite unrelated files.
- Update PROGRESS.md with actual execution status (not approved until reviewed), commands/tests, changed paths, findings and blockers. Record substantive decisions in DECISIONS.md. Update HANDOFF.md at meaningful checkpoints.

## Scientific rules
- No fabricated data, metrics, sources, or successful test claims.
- Verify source license, meter units, timestamp/timezone, missingness, duplicate keys and join cardinality before analysis.
- Raw data is immutable and local. Never publish raw/processed data, credentials, or artifacts until redistribution rights and sensitivity are checked.
- Use chronological splits; fit preprocessing and models on training data only. No future information in features; use validation for threshold/model selection and reserve test for final evaluation.
- Distinguish measured electricity from thermal chilled-water energy; do not calculate COP without matched equipment power and cooling output. Do not sum these as electrical consumption.
- Flag deviations for investigation, not diagnosed faults or proven waste. Scenario tariffs are not actual bills or guaranteed savings.
- Separate retrospective weather-adjusted estimation from operational forecasts using only information available at prediction time.

## Handoff
Return: task ID, status, changed files, commands and test outcomes, key findings, blockers, and one proposed next task. Keep it concise. Do not claim completion beyond evidence.

## Communication requirements

- Always communicate with the project owner in Arabic.
- Report actions, findings, errors, and recommendations in Arabic.
- Keep code, identifiers, file names, documentation, and dashboard labels in English.
- Keep responses concise.
- Do not use plugins or subagents unless explicitly authorized.
- Avoid publishing personal paths or sensitive environment details.
