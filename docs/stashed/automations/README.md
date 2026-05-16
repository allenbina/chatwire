# Stashed: Automations / Rule Engine

Removed 2026-05-15. The rule engine (auto-reply, webhook triggers, DSL
conditions, cron-scheduled rules) was removed because it conflicts with
chatwire's product philosophy: the tool is for personal, intentional
messaging — not automated responses.

## What's here

- `rules/` — the rule engine module (`__init__.py`, `cron.py`, `dsl.py`)
- `test_rules_engine.py` — unit tests for rule matching
- `test_automations_api.py` — API endpoint tests for rules CRUD
- `test_on_send_rules.py` — on-send trigger tests
- `test_schedule_rules.py` — cron schedule tests
- `AutomationsDslMode.test.tsx` — frontend DSL mode tests

## What was also removed (not stashed — diffs in git history)

- `web/main.py` rules CRUD endpoints (~80 lines)
- `SettingsPage.tsx` automations accordion section
- `_formToApiRule` / `_apiRuleToForm` helpers

## To restore

Check git history at the commit that removed automations for the full diff.
