# Product catalog

I built a small Django app for finding tools and electrical supplies. You can search by name or description and filter by category and tags.

## Run with Docker

Run this from the project folder.

```sh
docker compose up --build
```

Open [localhost:8000](http://localhost:8000). The app loads 108 sample products if the catalog is empty.

Run the tests in a second terminal.

```sh
docker compose exec web pytest
```

## Try a search

- [Pulling cables through walls](http://localhost:8000/?q=pulling+cables+through+walls) finds fish tape by its description.
- [Outdoor and waterproof](http://localhost:8000/?tag=outdoor&tag=waterproof) shows products with both tags.
- [Metal pipe](http://localhost:8000/?q=metal+pipe&category=hand-tools&tag=steel) limits the search to hand tools tagged “Steel”.

## Run Django locally

You'll need [uv](https://docs.astral.sh/uv/) and Postgres 14 or newer. To run just the database in Docker, use `docker compose up -d db`.

```sh
uv sync
uv run python manage.py migrate
uv run python manage.py seed_products
uv run pytest
uv run python manage.py runserver
```

Django connects to `localhost:5433` by default. The database name, username and password are all `catalog`. For another setup, set `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD`. The tests need permission to create a database.

## Try a larger catalog

With Docker running, this adds generated products until the catalog has 500,000 items.

```sh
docker compose exec web python manage.py seed_products --count 500000
```

[Design decisions and timings](DECISIONS.md) · [Claude Code transcripts](ai-transcripts/)
