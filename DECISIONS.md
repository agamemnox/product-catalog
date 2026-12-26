# Decisions

## How I interpreted the requirements

People may know what a product does without knowing its name. I search names and descriptions for any of the words they enter. Products matching more words come first. I break ties using Postgres ranking, with more weight on the name.

Users can choose one category and any number of tags. Products must have all the selected tags. With no search text, I apply the filters and sort by name.

## What I chose and why

I chose Postgres full-text search for ranking and matching different forms of a word. That would take extra work with `icontains`, and Elasticsearch would add another service to keep in sync.

I tested two ways to use a GIN index. Ranking 62,000 matches took 255 ms when I indexed the search expression directly and 52 ms when I stored it in a generated column. I chose the extra storage for faster ranking.

I kept everything in one Django app. The form validates input, the view handles the request and `search.py` builds the query. I can change how results are ranked without touching the view. Using GET makes searches easy to share.

## What I'd change at 500,000 products

I'd keep the current design. On 500,000 generated products, a search with a category and two tags took 110 ms for the full page (median of seven runs on Postgres 14).

I capped results at 1,000 so Postgres can stop counting at 1,001 and avoid skipping thousands of rows on later pages. Users can narrow the list with filters.

I'd check slow filters on real data before adding more indexes. In one test on Postgres 17, I tagged only the last 3,000 products in alphabetical order. Filtering took 1.9 seconds because Postgres scanned almost the entire name index.

## Where the AI was wrong or I overruled it

- The AI suggested showing partial matches only if nothing matched every word. I wanted users to see alternatives. When the first ranking rule gave poor results for partial matches, I switched to counting matched words.
- During review, the AI suggested showing filter links when a search matched a tag or category. I kept those filters separate because the brief treats text search and filtering as two different actions.
- The AI said each tag needed a subquery. I found that `GROUP BY` also worked. I kept one `EXISTS` per tag because it took 3 ms for two common tags against 447 ms with `GROUP BY`.
- The AI underestimated the cost of trigram matching. In one test, the full query took 636 ms with trigrams on names alone and 6.5 seconds when I included descriptions. I dropped trigrams during planning because the brief didn't ask for typo correction.
- I found the first version of `search.py` hard to follow. I moved filtering, query parsing and ranking into separate functions so `search_products` is easier to read.
- I replaced the AI's raw SQL for removing duplicate words with Python. It's easier to follow, though singular and plural forms can now count separately.

## What I left out and how long I spent

I skipped typo correction, synonyms and autocomplete. I spent about three hours on the assignment.
