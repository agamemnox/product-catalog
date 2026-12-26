# Product catalog with search

A small Django catalog of electrical and construction products. Describe what you need in your own words, narrow the results by category and tags, and combine all of it in one URL.

- Why it's built this way: [DECISIONS.md](DECISIONS.md)
- AI session transcripts: [ai-transcripts/](ai-transcripts/)

## Run it with Docker

You need Docker with Compose.

```
docker compose up --build
```

Open <http://localhost:8000>. The first start creates the tables and loads 108 sample products. Later starts skip the sample data if the catalog already contains products.

Run the tests in a second terminal while the app is running.

```
docker compose exec web pytest
```

## Run it without Docker

You need [uv](https://docs.astral.sh/uv/) and Postgres 14 or newer. To run only Postgres in Docker, use `docker compose up -d db`.

```
uv sync
uv run python manage.py migrate
uv run python manage.py seed_products
uv run pytest
uv run python manage.py runserver
```

By default, Django connects to `localhost:5433` with `catalog` as the database, user and password, which matches the Compose file. For another Postgres, set `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD`. The user needs permission to create databases, because the tests create their own.

`SECRET_KEY`, `DEBUG` and `ALLOWED_HOSTS` are also environment variables. Their defaults are for local use only.

## Things to try

| URL | Shows |
|---|---|
| [`/?q=stop electric shock in the bathroom`](http://localhost:8000/?q=stop+electric+shock+in+the+bathroom) | finding a GFCI outlet without knowing its name |
| [`/?q=pulling cables through walls`](http://localhost:8000/?q=pulling+cables+through+walls) | word forms: matches "pulling cable through finished walls" |
| [`/?tag=outdoor&tag=waterproof`](http://localhost:8000/?tag=outdoor&tag=waterproof) | products that have both tags |
| [`/?q=metal pipe&category=hand-tools&tag=steel`](http://localhost:8000/?q=metal+pipe&category=hand-tools&tag=steel) | search, category and tag together |
| [`/?category=nope`](http://localhost:8000/?category=nope) | a clear message for invalid input |

To edit products at `/admin/`, first run `python manage.py createsuperuser` (with `uv run` or `docker compose exec web` in front).

To try a larger catalog, add generated products until the total reaches 500,000. This took about a minute on my laptop.

```
uv run python manage.py seed_products --count 500000
```

## Where things are

```
config/                  settings and root URLs
catalog/
  models.py              Category, Tag, Product, the search column and the indexes
  search.py              the search query; knows nothing about HTTP
  forms.py               validates the URL parameters
  pagination.py          pages, capped at 1,000 results
  views.py               form -> search -> page
  data/products.json     sample products
  management/commands/seed_products.py
  tests/
```
