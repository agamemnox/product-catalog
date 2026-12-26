import pytest
from django.core.management import call_command

from catalog.models import Category, Product

pytestmark = pytest.mark.django_db


def test_loads_sample_products_with_categories_and_tags():
    call_command("seed_products")

    hammer = Product.objects.get(name="Claw Hammer 16 oz")
    assert hammer.category.slug == "hand-tools"
    assert {tag.slug for tag in hammer.tags.all()} == {"steel", "residential"}
    assert Product.objects.filter(tags=None).exists()


def test_second_run_adds_nothing_and_keeps_edits():
    call_command("seed_products")
    count = Product.objects.count()
    Product.objects.filter(name="Claw Hammer 16 oz").update(description="Edited")

    call_command("seed_products")

    assert Product.objects.count() == count
    assert Product.objects.get(name="Claw Hammer 16 oz").description == "Edited"


def test_rerun_preserves_renames_and_deletions():
    call_command("seed_products")
    Category.objects.filter(slug="hand-tools").update(slug="manual-tools")
    Product.objects.filter(name="Claw Hammer 16 oz").update(name="Framing Hammer")
    Product.objects.filter(name="Utility Knife").delete()
    count = Product.objects.count()

    call_command("seed_products")

    assert Product.objects.count() == count
    assert Product.objects.get(name="Framing Hammer").category.slug == "manual-tools"
    assert not Product.objects.filter(name="Utility Knife").exists()

    call_command("seed_products", count=count + 1)
    assert Product.objects.count() == count + 1
    assert not Product.objects.filter(name="Claw Hammer 16 oz").exists()


def test_repeated_product_name_does_not_break_a_rerun():
    call_command("seed_products")
    Product.objects.create(name="Claw Hammer 16 oz", category=Category.objects.first())

    call_command("seed_products")

    assert Product.objects.filter(name="Claw Hammer 16 oz").count() == 2


def test_count_tops_the_catalog_up_to_the_total():
    call_command("seed_products", count=150)
    assert Product.objects.count() == 150

    call_command("seed_products", count=200)
    assert Product.objects.count() == 200

    call_command("seed_products", count=100)
    assert Product.objects.count() == 200
