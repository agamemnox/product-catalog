# Decisions

## How I read the open requirements

- **"Don't know its exact name":** people describe what they need, so a product matches if it contains *any* word, in any form (drill, drills). Products with *every* word come first, then the best ranked.
- **Search by description:** the brief also mentions a name, so products have one. It's searched too, and counts for more.
- **Filters:** one category at a time. A product must have *all* selected tags.
- **No search text:** all products by name, with the filters still applied. Invalid input shows a message and no products.

## Main choices

| Choice | Rejected | Why |
|---|---|---|
| Postgres full-text search | `icontains`; Elasticsearch | The first scans every row and can't rank. The second is another service to run and keep in sync |
| Stored search column with a GIN index | Computing the text at query time | Ranking 62,000 matches: 52 ms against 255 ms |
| One `EXISTS` per tag | `GROUP BY / HAVING` | Two common tags: 3 ms against 447 ms |
| Results capped at 1,000, shown as "1,000+" | Exact counts, unlimited pages | Counting stops early, and nobody reads page 51 |
| Server-rendered page with a GET form | REST API and JavaScript | Less code, and every search is a link you can share |

## At 500,000 products

I loaded 500,000 generated products and timed complete page responses on a laptop (Postgres 14, warm cache, median of 7):

| Request | Time | Request | Time |
|---|---|---|---|
| Rare word | 6 ms | Two common tags | 9 ms |
| Common word (62,000 matches) | 75 ms | Two rare tags | 33 ms |
| Word in almost every product | 102 ms | Search + category + two tags | 114 ms |
| No search, page 1 or 50 | 8–9 ms | | |

The design stays the same. Query plans show the indexes in use, except when a search matches over a third of the catalog; Postgres then correctly reads the whole table. The cost to watch is ranking, which grows with the number of matches. If that became too slow, I'd rank only a limited set of matches first, and consider a search engine after that. Real product text is longer and more varied than generated text, so I'd measure again with it.

**Known weakness:** Postgres ranking doesn't know which words are rare. If no product has every word, "protect wires from rain" puts names containing "wire" above products about rain. Sorting by the number of words matched would be my next step.

## Where the AI was wrong or overruled

- **Overruled:** it wanted loose matches only when nothing matched exactly. They're now shown together, exact ones first.
- **Overruled:** its typo handling grew into a separate word list. I cut it, because typos aren't in the brief.
- **Wrong:** it said filtering by several tags needs a subquery per tag. `GROUP BY` also works; timing both settled it.
- **Wrong:** it expected loose matching with fuzzy names to be affordable at scale. Timing the full query showed it wasn't.

## Left out

Typo tolerance, partial words, synonyms and semantic search, searching tag names as text, product pages, an API, login, autocomplete, counts per filter and caching.

**Time spent:** TODO
