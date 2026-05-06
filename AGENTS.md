# anything2md project rules

## Operating principles

- Keep diffs small and reviewable. Avoid broad refactors unless explicitly requested.
- Search the repository before introducing APIs, configs, or paths.
- Use `uv` for Python versions, dependency management, scripts, tests, and checks.
- Default explanations to Chinese unless the user asks otherwise.

## Safety

- Never commit secrets, tokens, private keys, `.env` values, or credentials.
- If secrets are required, ask the user to provide them through environment variables.
- Do not add analytics, telemetry, or unexpected network calls.

## Product goal

- Convert mainstream documents into Markdown suitable for knowledge-base ingestion.
- Use `pymupdf4llm` for the standard PDF-first conversion path.
- Use `docling` for the advanced conversion path for richer layouts and document formats.
- Optimize Markdown for retrieval quality, not pixel-perfect visual reconstruction.

## Markdown target format

- Emit QMD-compatible YAML front matter.
- Required metadata fields: `title`, `source_file`, `source_type`, `converter`, `created_at`, `page_count`, and `knowledge_base`.
- Preserve page boundaries with stable markers:
  - `<!-- page: 1 -->`
  - `## Page 1`
- Prefer explicit headings and page boundaries so Hermes Agent + QMD retrieval can chunk predictably.

## Code quality

- Add or update tests for behavior changes when tests exist.
- Prefer type safety and explicit error handling.
- Add comments only when intent is non-obvious.
- Run the fastest relevant checks first:
  - `uv run pytest`
  - `uv run ruff check .`
  - `uv run pyright`

## Output etiquette

- For code changes, summarize what changed and list changed files.
- For debugging, include hypotheses, experiments, and the minimal fix.
- Use commit messages like `feat(reviewer): add reviewer function.`
