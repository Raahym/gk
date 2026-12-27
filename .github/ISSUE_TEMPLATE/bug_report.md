---
name: Bug report
about: Something in gk is broken or behaves unexpectedly
 title: "[bug] "
labels: bug
assignees: ''
---

## What happened

A short description of the bug.

## Minimal reproduction

The smallest `.gk` snippet or command that shows it:

```gk
cap exec
print exec(tainted("whoami"))
```

```bash
gk check repro.gk
```

## Expected vs actual

- **Expected:**
- **Actual:** (paste the error output, or attach `gk check --json repro.gk`)

## Environment

- `gk --version`:
- Python version (`python3 --version`):
- OS:
- Installed how? (`pip install -e .` / `pip install git+https://github.com/kukrejaagirish/gk` / `python3 -m gk.cli`)

## Anything else?

- [ ] I searched existing issues and did not find a duplicate.
- [ ] This is not a security vulnerability (those go to Security → Report a vulnerability).
