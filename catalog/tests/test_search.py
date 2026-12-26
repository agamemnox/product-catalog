import pytest

from catalog.models import Category, Tag
from catalog.search import search_products, split_words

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


def test_more_matched_terms_rank_first(make_product):
    make_product("Wire wire", "Wire, wire and more wire")
    make_product("Cover", "Keeps rain off a wire")
    make_product("Conduit", "Protects a wire from rain")
    make_product("Glove", "Warm")

    assert names(search_products("protect wire rain")) == ["Conduit", "Cover", "Wire wire"]


def test_matched_terms_count_across_name_and_description(make_product):
    make_product("Pipe pipe", "Pipe, pipe and more pipe")
    make_product("Pipe", "Made of metal")

    assert names(search_products("metal pipe")) == ["Pipe", "Pipe pipe"]


def test_products_with_equally_many_terms_are_ordered_by_rank(make_product):
    make_product("Bracket", "Holds a steel ladder")
    make_product("Steel ladder", "Eight steps")

    assert names(search_products("steel ladder")) == ["Steel ladder", "Bracket"]


@pytest.mark.parametrize(
    "query",
    ["pipe pipe pipe metal rain", "pipe Pipe PIPE metal rain", "pipe-pipe metal rain"],
)
def test_repeated_terms_count_once(make_product, query):
    make_product("Pipe", "Pipe")
    make_product("Roof", "Metal, keeps rain out")

    assert names(search_products(query)) == ["Roof", "Pipe"]


def test_common_words_do_not_count_as_terms(make_product):
    make_product("Box", "This is the box for the one that is in the shed")
    make_product("Roof", "Metal, keeps rain out")

    assert names(search_products("the one that is for metal and rain")) == ["Roof", "Box"]
    assert names(search_products("the that is for metal")) == ["Roof"]


@pytest.mark.parametrize(
    ("query", "words"),
    [
        ("Metal  PIPE metal", ["metal", "pipe"]),
        ("heavy-duty", ["heavy", "duty"]),
        ("metal,pipe,metal", ["metal", "pipe"]),
        ("indoor/outdoor", ["indoor", "outdoor"]),
        ("12-2 1/2 3.5", ["12-2", "1/2", "3.5"]),
        ("   ", []),
    ],
)
def test_split_words(query, words):
    assert split_words(query) == words


def test_name_match_ranks_above_description_match(make_product):
    make_product("Bracket", "Holds a ladder")
    make_product("Ladder", "Eight steps")

    assert names(search_products("ladder")) == ["Ladder", "Bracket"]


def test_equal_ranks_are_ordered_by_id(make_product):
    products = [make_product("Hammer", "Drives nails") for _ in range(3)]

    assert list(search_products("hammer")) == products


def test_order_always_ends_with_id():
    """Checks the query itself, because equal rows often come back in ID order by luck."""
    assert search_products("hammer").query.order_by[-1] == "id"
    assert search_products().query.order_by[-1] == "id"


@pytest.mark.parametrize("query", ["", "hammer"])
def test_search_vector_is_not_loaded(make_product, query):
    make_product("Hammer")

    assert "search_vector" in search_products(query)[0].get_deferred_fields()


@pytest.mark.parametrize("query", ["heavy-duty", "heavy duty"])
def test_hyphens_between_words_do_not_matter(make_product, query):
    make_product("Heavy-duty cord")
    make_product("Heavy duty cord")

    assert len(search_products(query)) == 2


@pytest.mark.parametrize("query", ["metal,pipe", "metal, pipe", "metal , pipe"])
def test_comma_separated_words_match_and_rank_like_spaces(make_product, query):
    make_product("Pipe")
    make_product("Metal pipe")
    make_product("Metal")

    assert names(search_products(query)) == names(search_products("metal pipe"))


def test_slashes_between_words_split_the_query(make_product):
    make_product("Outdoor light")

    assert names(search_products("indoor/outdoor")) == ["Outdoor light"]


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


def test_handles_as_many_terms_as_the_form_allows(make_product):
    make_product("Hammer")
    letters = " ".join(chr(ord("\u0430") + number) for number in range(96))

    assert names(search_products(f"{letters} hammer")) == ["Hammer"]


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
