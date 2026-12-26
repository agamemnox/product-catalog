# Implementation plan

**Status:** built. The plan is kept in line with the code where a decision changed; `DECISIONS.md` has the reasons and the final measurements.

Decisions and working rules are in `CLAUDE.md`. Do the steps in order and commit after each one. A step is done when its check passes.

## 0. Start of the session

- Start a fresh implementation session and save its transcript as `ai-transcripts/session-02-export.txt` when finished.
- Confirm which Git name and email to use. They will be visible in the public history.

## 1. Project skeleton

- `git init`, and a `.gitignore` that covers the assignment PDF, `.DS_Store`, `.venv` and `.env`.
- First commit: `CLAUDE.md`, this plan and the planning transcript.
- Set up uv (`pyproject.toml`, `uv.lock`) with Django 5.2 and psycopg 3, plus pytest and pytest-django as dev dependencies.
- Create the `config` project and the `catalog` app. Read the database settings, `SECRET_KEY` and `DEBUG` from environment variables.
- Add a small `Dockerfile` and a `docker-compose.yml` with a Postgres health check. Bind the web app and Postgres to localhost on ports 8000 and 5433.

**Check:** `docker compose up` serves a Django page, and `uv run pytest` connects to Postgres.

## 2. Models

- `Category` and `Tag`: unique name and slug.
- `Product`: name, description, category, tags, and the generated `search_vector` column (name weight A, description weight B, `english`).
- Indexes: GIN on `search_vector`; B-tree on `(category, name, id)` and `(name, id)`.
- Register all three in the admin.

**Check:** the migration runs on an empty database, and a test shows that `search_vector` updates when a product is edited.

## 3. Sample data

- `catalog/data/products.json`: about 100 hand-written electrical and construction products. Include products that can only be found through their description, some with no tags, some sharing several tags, and enough for several pages.
- `seed_products` loads that file only if the catalog is empty.
- `--count N` tops the catalog up to N products with generated ones, inserted in batches, then runs `ANALYZE`.
- `docker compose up` runs migrations and calls `seed_products`.

**Check:** tests cover a first run, a second run and a small `--count`.

## 4. Search

`search_products(query, category, tags)` in `catalog/search.py` returns an ordered queryset:

1. Filter by category, and add one `EXISTS` per tag.
2. With no search text, order by name, then ID.
3. With search text, keep products matching any word. Order by the number of distinct words matched, then rank, then ID. (First planned as "contains every word", then changed after testing.)
4. Split the search text on spaces, and on commas, hyphens and slashes between letters. Sizes such as "1/2" stay whole.

Don't load `search_vector` with the results, because it's large and never displayed.

**Check:** tests cover:

- a match in the name only, and in the description only
- word forms (drill/drills) and word order
- products matching more words ranked first, including when the words are split between name and description; repeated words count once
- name matches ranked above description matches
- the order always ends with the ID, and `search_vector` isn't loaded
- several tags, and search + category + tags together
- searches with only common words ("the") or only punctuation

## 5. Search page

- `forms.py`: search text (200 characters at most), category and tags. URLs use slugs, for example `/?q=wire&category=hand-tools&tag=steel&tag=compact`.
- `views.py`: form, then search, then paginator. An invalid page number goes to the nearest valid page.
- Cap results at 1,000. The count query must stop at the cap and must not calculate ranks.
- Template: form, result count, product list, page links that keep the search and filters, and clear "no results" and error messages.

**Check:** tests cover:

- search and filters combined in one URL, and kept in the page links
- blank, too long and null-character searches; HTML in the search text is escaped
- unknown category or tag, and a repeated tag
- page 0, page 9999 and page "abc"
- the 1,000-result cap
- the number of database queries doesn't grow with the number of products shown

Then try the page by hand in a browser.

## 6. Check at 500,000 products

- Run `seed_products --count 500000` on a local database.
- Record timings and `EXPLAIN ANALYZE` plans for: a rare word, a common word, several common words, common tags, rare tags, search + category + tags, browsing without a search, a late page, and the count query.
- Confirm that the queries use the indexes. If something is slow, bring options before adding anything.

**Check:** `DECISIONS.md` summarizes the timings and slow cases.

## 7. Documentation

- `README.md`: what it is, how to run it with Docker, how to run it locally, how to run the tests, and a few example searches.
- `DECISIONS.md`, one page at most:
  - how we interpreted the open requirements
  - main choices and rejected alternatives
  - what changes at 500,000 products
  - where the AI was wrong or overruled (list below)
  - what was left out, and time spent (about 3 hours)

From the planning session, for the AI section:

- Overruled: the AI wanted looser matches only when nothing matched exactly. They're now shown together, best matches first.
- Overruled: the AI's typo handling grew to a word list with Levenshtein. It was cut because typos aren't a requirement.
- Wrong: it said many-to-many tags need a subquery per tag. `GROUP BY / HAVING` also works; `EXISTS` was chosen after timing both.
- Wrong: it suggested that any-word matching with name trigrams would be affordable at scale. Timing the full query showed 636 ms.

**Check:** `DECISIONS.md` fits on one page and reports the measurements from step 6.

## 8. Final check

- Clone the repo into an empty folder and follow the README exactly.
- Run all the tests there.
- Search the files, transcripts and Git history for personal details and secrets.
- Add Claude Code's own `/export` of each session to `ai-transcripts/`.
- Confirm that the assignment PDF isn't in the repo.
