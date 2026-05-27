# ADR 0001: Flat Module Layout

## Status

Accepted

## Date

2025-05-15

## Context

Python projects typically use a nested package layout with an __init__.py at the root. Chatwire started as a small collection of scripts and grew into a multi-module application. Restructuring into a nested package would require rewriting every import across all modules, tests, plugins, and documentation.

The project uses setuptools with both py-modules (for top-level .py files) and packages.find (for subdirectories like integrations/, web/, migrations/).

## Decision

Keep the flat module layout: top-level .py files for core modules, with subdirectories (integrations/, web/, migrations/) discovered via packages.find.

The pyproject.toml lists each root module explicitly in py-modules and uses packages.find with include for subdirectory packages.

## Consequences

- Positive: No sweeping import rewrite needed. Adding a new root module is a one-line addition to py-modules.
- Positive: Subdirectories still get proper package semantics (relative imports, __init__.py discovery).
- Negative: Every new root-level .py file must be added to the py-modules list in pyproject.toml or it will be missing from the installed wheel.
- Negative: IDE tooling sometimes struggles with flat layouts for auto-import and refactoring.
