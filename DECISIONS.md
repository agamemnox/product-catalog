# Decisions

## How I read the open requirements

- **"Don't know its exact name":** people describe what they need, so a product matches if it contains *any* word, in any form (drill, drills). Products with the *most* matching words come first, then the best ranked. Common words ("the") don't count, and a repeated word counts once.
- **Search by description:** the brief also mentions a name, so products have one. It's searched too, and counts for more.
- **Filters:** one category at a time. A product must have *all* selected tags.
- **No search text:** all products by name. Invalid input shows a message and no products.

## Main choices

| Choice | Rejected | Why |
|---|---|---|
| Postgres full-text search | `icontains`; Elasticsearch | One scans every row and can't rank; the other is a second service to keep in sync |
| Stored search column, GIN index | Computing it at query time | Ranking 62,000 matches: 52 ms against 255 ms |
| One `EXISTS` per tag | `GROUP BY / HAVING` | Two common tags: 3 ms against 447 ms |
| Results capped at 1,000 | Exact counts, unlimited pages | Counting can stop early |
| Server-rendered GET form | REST API and JavaScript | Less code, and every search is a link |

## At 500,000 products

I loaded 500,000 generated products and timed full page responses on a laptop (Postgres 14, warm cache, median of 7): rare word **8 ms**, common word with 62,000 matches **80 ms**, word in almost every product **100 ms**, two common tags **10 ms**, two rare tags **30 ms**, search + category + two tags **110 ms**, no search **8 ms**. The worst I found, 30 common words in one search, took **0.7 s**.

The design stays the same. Queries use the indexes, except when a search matches over a third of the catalog and Postgres correctly reads the whole table. The cost to watch is ranking, which grows with the number of matches. If it became too slow, I'd rank only a limited set of matches, then consider a search engine. Real text is more varied than generated text, so I'd measure again with it.

## Where the AI was wrong or overruled

- **Overruled:** it wanted loose matches only when nothing matched exactly. They're now shown together, best matches first.
- **Wrong:** it ranked only by "has every word or not", so "protect wires from rain" listed a wire stripper first. We now count matching words.
- **Overruled:** it used raw SQL to spot repeated words. Plain Python is simpler; the cost is that "pipe pipes" counts as two words.
- **Overruled:** its typo handling grew into a separate word list. I cut it, because typos aren't in the brief.
- **Wrong:** it said filtering by several tags needs a subquery per tag. `GROUP BY` also works; timing settled it.
- **Wrong:** it expected loose matching with fuzzy names to be affordable at scale. Timing showed it wasn't.

## Left out

Typo tolerance, partial words, synonyms and semantic search, searching tag names as text, product pages, an API, login, autocomplete, counts per filter and caching.

**Time spent:** TODO
