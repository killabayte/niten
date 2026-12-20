The project is the repository that holds this run. `operations.md` describes the hosts. Tests run with `python3 -m unittest`.

# Shinobi research

## Findings

- **Requirement** [T1] Production stays as it is. Limit the change to staging.
- **Alternative, full coverage** [T1, L1, L2] The setting `retries` already repeats a refused message in each environment. It is 0 in `[DEFAULT]`, and no environment overrides it. Check: `python3 rehearse.py staging 3`.

## Evidence

- [T1] User message 1
- [L1] repo 1, send.py, `attempts()` and `send()`
- [L2] repo 1, settings.ini
