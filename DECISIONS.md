# Decisions

## How search works

I wanted someone to find fish tape by typing `pulling cables through walls`. That's why I search descriptions as well as names.

At first, I gave priority to products that matched every word. When I tried `protect wires from rain`, nothing matched all three words. A wire stripper came first because “wire” was in its name.

Now I include products that match any word and put those with the most matches first. EMT conduit now comes first because it matches both “protect” and “wires”. To break ties, I use the Postgres ranking with more weight on the product name.

I let users filter by one category and any number of tags. Products must have all the selected tags. If the search box is empty, I apply the filters and sort by name.

## Why I chose Postgres

Full-text search handles word forms like “drill” and “drilling” and ranks results. A simple `icontains` search can't do both. Elasticsearch would add another service to keep in sync.

Postgres keeps the search column up to date. I added a GIN index to find matches quickly and capped results at 1,000 to avoid counting every match.

## How I checked the AI's advice

The AI said filtering by multiple tags required one subquery per tag. I tried `GROUP BY` too. Both worked. For two common tags, `GROUP BY` took 447 ms and one `EXISTS` per tag took 3 ms, so I kept `EXISTS`.

## At 500,000 products

I'd keep this design. With generated data on Postgres 14, a common word took 80 ms and a search with a category and two tags took 110 ms. I timed the whole page on my laptop and took the median of seven runs with a warm cache.

I'd check how tags are distributed in a real catalog. In one test on Postgres 17, I sorted the products by name and tagged the last 3,000. Filtering by that tag took 1.9 seconds because Postgres scanned almost the entire name index.

## What I left out

I skipped typo correction, synonyms and autocomplete. Sizes have to match exactly, so `12-2` won't find `12/2`.

I spent about three hours on the assignment.
