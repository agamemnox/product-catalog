# Decisions

## How I interpreted the requirements

People may know what a product does without knowing its name. I search names and descriptions for any of the words they enter. Products matching more words come first. I break ties using Postgres ranking, with more weight on the name.

Users can choose one category and any number of tags. Products must have all the selected tags. With no search text, I apply the filters and sort by name.

## What I chose and why

I chose Postgres full-text search for ranking and matching different forms of a word. That would take extra work with `icontains`, and Elasticsearch would add another service to keep in sync.

I use a generated column so Postgres can reuse the processed text across searches. A GIN index speeds up lookups. I used a simple GET form so users can share a search by copying its URL.

## What I'd change at 500,000 products

I'd keep Postgres and the 1,000-result cap. With 500,000 generated products, a search with a category and two tags took 110 ms for the full page (median of seven runs on Postgres 14).

One tag filter took 1.9 seconds on Postgres 17. Only the last 3,000 products in alphabetical order had that tag, so Postgres scanned almost the entire name index. I'd check query plans for slow filters on real data before changing the indexes.

For production, I'd serve Django with Gunicorn, run migrations once per release and leave sample data out of the deployment.

These timings are for one request at a time. I'd test concurrent searches and track p95 response time, CPU usage and open database connections. If the web server hits its CPU limit while Postgres has spare capacity, I'd add more web servers. If connections approach the Postgres limit, I'd use PgBouncer for connection pooling.

## Where the AI was wrong or I overruled it

- The AI suggested hiding partial matches whenever a product matched every word. I kept partial matches in the same list so users could see alternatives.
- We first grouped results by whether they matched every word. That gave poor results when all matches were partial, so I switched to counting matched words.
- The AI said each tag needed a subquery. I found that `GROUP BY` also worked. I kept one `EXISTS` per tag because it took 3 ms for two common tags against 447 ms with `GROUP BY`.
- The AI underestimated the cost of trigram matching. In one test, the full query took 636 ms with trigrams on names alone and 6.5 seconds when I included descriptions. I dropped trigrams during planning because the brief didn't ask for typo correction.
- I found the first version of `search.py` hard to follow. I moved filtering, query parsing and ranking into separate functions so `search_products` is easier to read.
- I replaced the AI's raw SQL for removing duplicate words with Python. It's easier to follow, though singular and plural forms can now count separately.

## What I left out and how long I spent

I skipped typo correction, synonyms and autocomplete. I kept categories and tags as filters only.

I spent about three hours on the assignment.
