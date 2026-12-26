import pytest
from django.utils.text import slugify

from catalog.models import Category, Product, Tag


@pytest.fixture
def make_product(db):
    """Create a product, along with its category and tags, from plain names."""

    def make(name, description="", category="Tools", tags=()):
        category, _ = Category.objects.get_or_create(
            slug=slugify(category), defaults={"name": category}
        )
        product = Product.objects.create(name=name, description=description, category=category)
        for tag in tags:
            product.tags.add(Tag.objects.get_or_create(slug=slugify(tag), defaults={"name": tag})[0])
        return product

    return make
