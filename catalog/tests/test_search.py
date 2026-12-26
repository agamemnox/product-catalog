import pytest

from catalog.models import Category, Tag
from catalog.search import search_products

pytestmark = pytest.mark.django_db


def names(products):
    return [product.name for product in products]


def test_matches_name_only_and_description_only(make_product):
    make_product("Hammer", "Drives nails")
    make_product("Wrench", "Turns bolts")

    assert names(search_products("hammer")) == ["Hammer"]
    assert names(search_products("bolts")) == ["Wrench"]


@pytest.mark.parametrize("query", ["drill", "drills", "DRILLING", "  drill  "])
def test_matches_other_forms_of_a_word(make_product, query):
    make_product("Drill")
    make_product("Hammer")

    assert names(search_products(query)) == ["Drill"]


def test_word_order_does_not_matter(make_product):
    make_product("Tubing", "Bends metal pipe")

    assert names(search_products("pipe metal")) == ["Tubing"]


def test_every_word_ranks_above_any_word(make_product):
    make_product("Pipe", "Pipe, pipe and more pipe")
    make_product("Coupling", "Joins pipe made of any metal")
    make_product("Glove", "Warm")

    assert names(search_products("metal pipe")) == ["Coupling", "Pipe"]


def test_every_word_counts_across_name_and_description(make_product):
    make_product("Pipe pipe", "Pipe, pipe and more pipe")
    make_product("Pipe", "Made of metal")

    assert names(search_products("metal pipe")) == ["Pipe", "Pipe pipe"]


def test_name_match_ranks_above_description_match(make_product):
    make_product("Bracket", "Holds a ladder")
    make_product("Ladder", "Eight steps")

    assert names(search_products("ladder")) == ["Ladder", "Bracket"]


def test_equal_ranks_are_ordered_by_id(make_product):
    products = [make_product("Hammer", "Drives nails") for _ in range(3)]

    assert list(search_products("hammer")) == products


@pytest.mark.parametrize("query", ["heavy-duty", "heavy duty"])
def test_hyphens_between_words_do_not_matter(make_product, query):
    make_product("Heavy-duty cord")
    make_product("Heavy duty cord")

    assert len(search_products(query)) == 2


@pytest.mark.parametrize("size", ["12-2", "12/2", "1/2", "3.5"])
def test_sizes_are_matched_whole(make_product, size):
    make_product(f"Cable {size}")
    make_product("Cable 2")

    assert names(search_products(size)) == [f"Cable {size}"]


@pytest.mark.parametrize("query", ["the", "and of the", "!!!", "&|:*()<->", "-", "'"])
def test_common_words_and_punctuation_match_nothing(make_product, query):
    make_product("The hammer", "One of the best, and the cheapest!!!")

    assert names(search_products(query)) == []


@pytest.mark.parametrize("query", ["the hammer", "hammer !", "hammer & | nothing", "-hammer"])
def test_common_words_and_punctuation_are_ignored_next_to_real_words(make_product, query):
    make_product("Hammer")

    assert names(search_products(query)) == ["Hammer"]


def test_handles_as_many_words_as_the_form_allows(make_product):
    make_product("Hammer")

    assert names(search_products("x " * 96 + "hammer")) == ["Hammer"]


def test_no_query_returns_everything_by_name(make_product):
    make_product("Wrench")
    make_product("Hammer")

    assert names(search_products()) == ["Hammer", "Wrench"]
    assert names(search_products("   ")) == ["Hammer", "Wrench"]


def test_filters_by_category(make_product):
    make_product("Hammer", category="Tools")
    make_product("Lamp", category="Lighting")

    lighting = Category.objects.get(slug="lighting")
    assert names(search_products(category=lighting)) == ["Lamp"]


def test_product_must_have_all_tags(make_product):
    make_product("Both", tags=["Steel", "Outdoor"])
    make_product("Steel only", tags=["Steel"])
    make_product("Untagged")

    assert names(search_products(tags=Tag.objects.filter(slug="steel"))) == ["Both", "Steel only"]
    assert names(search_products(tags=Tag.objects.all())) == ["Both"]


def test_combines_query_category_and_tags(make_product):
    make_product("Match", "metal pipe", category="Tools", tags=["Steel", "Outdoor"])
    make_product("Wrong text", "wooden shelf", category="Tools", tags=["Steel", "Outdoor"])
    make_product("Wrong category", "metal pipe", category="Lighting", tags=["Steel", "Outdoor"])
    make_product("Missing tag", "metal pipe", category="Tools", tags=["Steel"])

    results = search_products(
        "metal pipe", category=Category.objects.get(slug="tools"), tags=Tag.objects.all()
    )
    assert names(results) == ["Match"]
