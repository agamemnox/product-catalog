import pytest
from django.db.models import ProtectedError

from catalog.models import Product


def test_search_vector_follows_edits(make_product):
    product = make_product("Hammer", "Drives nails")

    product.name = "Wrench"
    product.description = "Turns bolts"
    product.save()

    assert Product.objects.filter(search_vector="wrench bolts").exists()
    assert not Product.objects.filter(search_vector="hammer").exists()
    assert not Product.objects.filter(search_vector="nails").exists()


def test_category_in_use_cannot_be_deleted(make_product):
    product = make_product("Hammer")

    with pytest.raises(ProtectedError):
        product.category.delete()
