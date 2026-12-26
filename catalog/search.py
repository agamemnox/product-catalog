"""Product search. Knows nothing about HTTP, forms or pages."""

import operator
import re
from functools import reduce

from django.contrib.postgres.search import SearchQuery, SearchRank
from django.db.models import BooleanField, Exists, ExpressionWrapper, F, OuterRef, Q

from .models import SEARCH_CONFIG, Product

# Split on spaces, and on hyphens between letters so that "heavy-duty" also finds
# "heavy duty". Sizes such as "12-2" and "1/2" stay whole.
WORD_SEPARATOR = re.compile(r"\s+|(?<=[^\W\d])-(?=[^\W\d])")


def search_products(query="", category=None, tags=()):
    """
    Return the products in `category` that have all of `tags` and match `query`.

    A product matches when it contains any word of the query. Products containing
    every word come first, then the best ranked. Without a query, all products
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

    words = [
        SearchQuery(word, config=SEARCH_CONFIG) for word in WORD_SEPARATOR.split(query) if word
    ]
    if not words:
        return products.order_by("name", "id")

    any_word = reduce(operator.or_, words)
    every_word = reduce(operator.and_, words)
    has_every_word = ExpressionWrapper(Q(search_vector=every_word), output_field=BooleanField())
    return products.filter(search_vector=any_word).order_by(
        has_every_word.desc(), SearchRank(F("search_vector"), any_word).desc(), "id"
    )
