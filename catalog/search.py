"""Product search. Knows nothing about HTTP, forms or pages."""

import operator
import re
from functools import reduce

from django.contrib.postgres.search import SearchQuery, SearchRank
from django.db import connection
from django.db.models import Case, Exists, F, OuterRef, When

from .models import SEARCH_CONFIG, Product

# Split on spaces, and on hyphens between letters so that "heavy-duty" also finds
# "heavy duty". Sizes such as "12-2" and "1/2" stay whole.
WORD_SEPARATOR = re.compile(r"\s+|(?<=[^\W\d])-(?=[^\W\d])")


def search_products(query="", category=None, tags=()):
    """
    Return the products in `category` that have all of `tags` and match `query`.

    A product matches when it contains any term of the query. Products containing
    the most terms come first, then the best ranked. Without a query, all products
    are returned by name.
    """
    products = (
        Product.objects.select_related("category")
        .prefetch_related("tags")
        .defer("search_vector")  # large, and never displayed
    )
    if category:
        products = products.filter(category=category)
    for tag in tags:
        product_has_tag = Product.tags.through.objects.filter(product=OuterRef("pk"), tag=tag)
        products = products.filter(Exists(product_has_tag))

    words = [word for word in WORD_SEPARATOR.split(query) if word]
    if not words:
        return products.order_by("name", "id")

    terms = [SearchQuery(word, config=SEARCH_CONFIG) for word in distinct_terms(words)]
    if not terms:
        return products.none()

    any_term = reduce(operator.or_, terms)
    matched_terms = sum(Case(When(search_vector=term, then=1), default=0) for term in terms)
    return products.filter(search_vector=any_term).order_by(
        matched_terms.desc(), SearchRank(F("search_vector"), any_term).desc(), "id"
    )


def distinct_terms(words):
    """
    Drop stop words ("the") and keep one of each group of words that Postgres
    treats as the same ("drill", "Drills"), so that no term is counted twice.
    """
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT min(word)
            FROM unnest(%s::text[]) AS word, plainto_tsquery(%s::regconfig, word) AS term
            WHERE numnode(term) > 0
            GROUP BY term
            ORDER BY min(word)
            """,
            [words, SEARCH_CONFIG],
        )
        return [word for (word,) in cursor.fetchall()]
