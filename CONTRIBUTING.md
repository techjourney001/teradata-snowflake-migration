# Contributing

1. Create a branch: `feature/…`, `fix/…`, `docs/…` or `chore/…`.
2. Run the checks (Python 3.11):
   ```bash
   pip install -r requirements-dev.txt
   ruff check .
   pytest
   python -m ads_migration.pipeline
   ```
3. Open a pull request. CI repeats the same checks, including the full reconciliation.
4. Merge when every check is green.

- After changing a legacy job, run `python -m ads_migration.convert`. After changing the generator or the emulator, run both of them again. The tests fail if the committed files are out of date.
- Never change the legacy results to make a model match. Find the difference in behaviour and record it in `docs/differences.md`.

## Diagrams

The diagrams in the README are PNG files, so they load quickly. To change one, edit its `.mmd` source in `docs/diagrams/` and export it again:

```bash
npx -p @mermaid-js/mermaid-cli mmdc -i docs/diagrams/architecture.mmd -o docs/diagrams/architecture.png -s 2
```
