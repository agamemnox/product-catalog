# Product catalog with search

Django take-home assignment. **Status:** built, following `IMPLEMENTATION_PLAN.md`. Still open: the time spent in `DECISIONS.md`.

## What the assignment asks for

- Help a user find the right product quickly, even without knowing its exact name.
- Search by description, filter by category and tags, and combine all of these in one request.
- A product has a description, one category and any number of tags.
- Small today, expected to reach 500,000 products. Show how the design copes; loading that many isn't required.
- Python and Django backend, with enough sample data to try every feature. Visual design isn't assessed.
- Deliverables, in a public Git repo with its history kept as is: source and sample data, `README.md` (run from a clean checkout), `DECISIONS.md` (one page at most), `ai-transcripts/`.
- Graded on problem framing, code quality, search and data access, testing (including unexpected input), use of AI, and clear English docs.
- A live interview follows, where the code is explained and extended. Keep it easy to explain.

## Working rules

- **Don't overengineer.** Build only what the assignment asks for. List extras as left out in `DECISIONS.md`.
- **Decide together.** For a meaningful new decision, give a few options with pros and cons and a recommendation, then wait for an answer.
- **Transcript.** Add every prompt and response, verbatim and in order, to `ai-transcripts/session-NN.md`, with a new file per session. Never summarize or skip, and keep dead ends.
- **Privacy.** The repo is public. Keep personal details, local paths and secrets out of every file, and mark removals in transcripts as `[removed: ...]`.
- **Measure before claiming.** Back performance statements with a timing or a query plan.
- Make small commits, one per finished piece of work, with its tests. Don't rewrite history.

## Decisions

| Topic | Decision |
|---|---|
| Stack | Django 5.2 LTS, Postgres, psycopg 3; uv for dependencies; pytest + pytest-django |
| Running it | Docker Compose for Postgres and Django; database settings from environment variables, with defaults for running locally |
| Structure | One `catalog` app; the search query lives in `catalog/search.py` and knows nothing about HTTP |
| Interface | One server-rendered page with a GET form; no JavaScript framework or API |
| Input | A Django form validates everything; invalid input shows a clear message and no results |
| Product | `name` (added by us, since the brief mentions one), `description`, `category`, `tags` |
| Search engine | Postgres full-text search only, English |
| Search column | Generated column, name weighted above description, with a GIN index |
| Matching | Any word matches. Products matching the most words come first, then FTS rank, then ID. Stop words don't count and a repeated word counts once, but "pipe pipes" counts as two (accepted, to avoid raw SQL) |
| Category | One per product; filter by one at a time |
| Tags | Many-to-many. A product must have all selected tags; one `EXISTS` per tag |
| No search text | Show all products by name; filters still apply |
| Pagination | Numbered pages, 20 per page, capped at 1,000 results and shown as "1,000+" |
| Scale check | `seed_products --count N`, run once at 500,000 with real timings |

**Left out on purpose:** typo tolerance, partial words, synonyms and semantic search, product detail page, REST API, login, autocomplete, result counts per filter, caching.

## Why, in short

- **Generated column, not a functional index:** ranking 62,000 matches took 52 ms against 255 ms, because the functional index makes Postgres re-parse the text of every match.
- **`EXISTS` per tag, not `GROUP BY / HAVING`:** browsing with two common tags took 3 ms against 447 ms.
- **No typo tolerance:** it isn't a requirement. If it's ever needed, a word list with Levenshtein beat trigrams on descriptions (102 ms against 6.5 s).

The first two were measured with the real code and 500,000 generated products. The typo figures come from a throwaway test during planning.

## Commands

```
docker compose up                          # Postgres and Django, with sample data
docker compose up -d db                    # Postgres only, for running Django locally
uv run python manage.py runserver
uv run pytest
uv run python manage.py seed_products [--count N]
```
