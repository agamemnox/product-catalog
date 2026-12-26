# Decisions

## How I read the open requirements

- **Search.** A product can match any query word in its name or description. I rank by the number of matching words, then by Postgres rank, giving the name more weight. This helps with vague queries, though later results can be less relevant.
- **Words.** English stemming matches "drill" and "drills". I ignore common words and count repeated words once.
- **Filters.** Users can choose one category and any number of tags. A product must have all selected tags.
- **Empty search.** I show products by name and still apply filters. Invalid input shows an error and no results.

## Main choices

| Choice | Rejected | Why |
|---|---|---|
| Postgres full-text search | `icontains`, Elasticsearch | Substring search scans rows. Elasticsearch adds a service to keep in sync. |
| Stored search column, GIN index | Computing it at query time | Ranking 62,000 matches took 52 ms vs. 255 ms |
| One `EXISTS` per tag | `GROUP BY / HAVING` | Two common tags took 3 ms vs. 447 ms |
| Results capped at 1,000 | Exact counts, unlimited pages | I stop counting at 1,001 |
| Server-rendered GET form | REST API and JavaScript | Every search has a shareable URL |

## At 500,000 products

I timed full pages on a laptop with 500,000 generated products (Postgres 14, warm cache, median of 7 runs). Browsing and a rare word each took **8 ms**. A common word with 62,000 matches took **80 ms** and a word in almost every product took **100 ms**. Filtering by two common tags took **10 ms** and two rare tags **30 ms**. Search with a category and two tags took **110 ms**. A 30-word query took **0.7 s**.

I'd keep this design at that scale. One outlier took **1.9 s** on Postgres 17 in Docker. Only the last 3,000 products alphabetically had the requested tag, so Postgres walked almost the entire name index. I'd check tag distribution and ranking costs on real data before considering a separate search engine.

## Where I challenged the AI

- It suggested showing loose matches only when no product matched every word. I chose one ranked list.
- We initially ranked by whether a product matched every word. "Protect wires from rain" put a wire stripper first. Counting matching words moved conduit to the top.
- I replaced raw SQL for duplicate words with Python. The trade-off is that "pipe pipes" counts twice.
- The AI said each tag needed a subquery. I tested `GROUP BY` too and kept `EXISTS` based on the timings.
- The AI underestimated the cost of fuzzy name matching. I dropped its separate spelling dictionary as typo correction was outside the brief.

## Left out

Typo tolerance, partial words, synonyms and semantic search, searching tag names as text, product pages, an API, login, autocomplete, counts per filter and caching.

Postgres indexes "indoor/outdoor" as one token, so searching for either word misses it. Sizes must match exactly. For example, "12-2" misses "12/2".

**Time spent:** About 3 hours, including planning, implementation and review.
