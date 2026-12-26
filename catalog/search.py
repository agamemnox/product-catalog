"""Product search. Knows nothing about HTTP, forms or pages."""

import operator
import re
from functools import reduce

from django.contrib.postgres.search import SearchQuery, SearchRank
from django.db.models import Case, Exists, F, OuterRef, When

from .models import SEARCH_CONFIG, Product

# Split on spaces, and on hyphens and slashes between letters, so that "heavy-duty"
# also finds "heavy duty". Sizes such as "12-2" and "1/2" stay whole.
WORD_SEPARATOR = re.compile(r"\s+|(?<=[^\W\d])[-/](?=[^\W\d])")


def search_products(query="", category=None, tags=()):
    """
    Return the products in `category` that have all of `tags` and match `query`.

    Without a query, all products are returned by name.
    """
    products = (
        Product.objects.select_related("category")
        .prefetch_related("tags")
        .defer("search_vector")  # large, and never displayed
    )
    products = filter_products(products, category, tags)
    words = split_words(query)
    if not words:
        return products.order_by("name", "id")
    return match_and_rank(products, words)


def filter_products(products, category, tags):
    """Keep the products in `category`, if given, that have every one of `tags`."""
    if category:
        products = products.filter(category=category)
    for tag in tags:
        product_has_tag = Product.tags.through.objects.filter(product=OuterRef("pk"), tag=tag)
        products = products.filter(Exists(product_has_tag))
    return products


def split_words(query):
    """Return the query's words in lowercase, each one once."""
    words = WORD_SEPARATOR.split(query.lower())
    return list(dict.fromkeys(word for word in words if word))


def match_and_rank(products, words):
    """
    Keep the products that contain any of the words. Those that match the most
    words come first, then the best ranked.

    Stop words ("the") never match, so they don't affect the order. Forms of the
    same word ("pipe", "pipes") count separately when the query has both.
    """
    terms = [SearchQuery(word, config=SEARCH_CONFIG) for word in words]
    any_term = reduce(operator.or_, terms)
    matched_terms = sum(Case(When(search_vector=term, then=1), default=0) for term in terms)
    return products.filter(search_vector=any_term).order_by(
        matched_terms.desc(), SearchRank(F("search_vector"), any_term).desc(), "id"
    )
