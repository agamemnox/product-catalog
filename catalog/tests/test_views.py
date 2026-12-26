from urllib.parse import parse_qs, urlsplit

import pytest
from django.core.management import call_command
from django.urls import reverse
from pytest_django.asserts import assertContains, assertNotContains

from catalog.models import Product
from catalog.pagination import CappedPaginator
from catalog.search import search_products

pytestmark = pytest.mark.django_db

URL = reverse("catalog:product_list")


def product_names(response):
    return [product.name for product in response.context["page"]]


@pytest.fixture
def many_products(make_product):
    """45 matching products, which fill three pages."""
    first = make_product("Pipe 00", "metal", tags=["Steel", "Outdoor"])
    for number in range(1, 45):
        product = Product.objects.create(
            name=f"Pipe {number:02}", description="metal", category=first.category
        )
        product.tags.set(first.tags.all())


def test_shows_all_products_by_default(client, make_product):
    make_product("Hammer", "Drives nails", tags=["Steel"])
    make_product("Drill")

    response = client.get(URL)

    assert product_names(response) == ["Drill", "Hammer"]
    assertContains(response, "2 products")
    assertContains(response, "Drives nails")


def test_search_with_sample_products(client):
    call_command("seed_products")
    searches = {
        "hammer drill": "Rotary Hammer SDS-Plus",
        "outdoor light": "LED Flood Light 50W",
        "protect my hands from cuts": "Cut-Resistant Gloves",
        "copper wire": "THHN Wire 12 AWG 500 ft",
    }
    for query, expected in searches.items():
        assert product_names(client.get(URL, {"q": query}))[0] == expected, query


def test_combines_search_and_filters_in_one_url(client, make_product):
    make_product("Match", "metal pipe", category="Tools", tags=["Steel", "Outdoor"])
    make_product("Wrong text", "shelf", category="Tools", tags=["Steel", "Outdoor"])
    make_product("Wrong category", "metal pipe", category="Lighting", tags=["Steel", "Outdoor"])
    make_product("Missing tag", "metal pipe", category="Tools", tags=["Steel"])

    response = client.get(f"{URL}?q=metal+pipe&category=tools&tag=steel&tag=outdoor")

    assert product_names(response) == ["Match"]
    assertContains(response, '<option value="tools" selected>Tools</option>', html=True)


def test_page_links_keep_search_and_filters(client, many_products):
    response = client.get(f"{URL}?q=metal&category=tools&tag=steel&tag=outdoor&page=2")

    links = [
        parse_qs(urlsplit(part.split('"')[0]).query)
        for part in response.content.decode().replace("&amp;", "&").split('href="')
        if part.startswith("?")
    ]
    filters = {"q": ["metal"], "category": ["tools"], "tag": ["steel", "outdoor"]}
    assert links == [{**filters, "page": ["1"]}, {**filters, "page": ["3"]}]


@pytest.mark.parametrize(
    ("page", "expected"),
    [("1", 1), ("2", 2), ("0", 1), ("-5", 1), ("9999", 3), ("abc", 1), ("", 1), ("9" * 5000, 1)],
)
def test_invalid_page_goes_to_the_nearest_page(client, many_products, page, expected):
    response = client.get(URL, {"page": page})

    assert response.status_code == 200
    assert response.context["page"].number == expected


def test_pages_do_not_repeat_or_skip_products(client, many_products):
    seen = []
    for page in (1, 2, 3):
        seen += product_names(client.get(URL, {"q": "metal", "page": page}))

    assert len(seen) == len(set(seen)) == 45


def test_blank_search_shows_all_products(client, make_product):
    make_product("Hammer")

    assert product_names(client.get(URL, {"q": "   ", "category": ""})) == ["Hammer"]


def test_no_results_message(client, make_product):
    make_product("Hammer")

    assertContains(client.get(URL, {"q": "banana"}), "No products found")


@pytest.mark.parametrize(
    ("params", "message"),
    [
        ({"q": "x" * 201}, "at most 200 characters"),
        ({"q": "ham\x00mer"}, "Null characters are not allowed"),
        ({"category": "nope"}, "This category doesn&#x27;t exist."),
        ({"category": "to\x00ols"}, "Null characters are not allowed"),
        ({"tag": ["steel", "nope"]}, "The tag “nope” doesn&#x27;t exist."),
        ({"tag": "ste\x00el"}, "Null characters are not allowed"),
    ],
)
def test_invalid_input_shows_a_message_and_no_products(client, make_product, params, message):
    make_product("Hammer", tags=["Steel"])

    response = client.get(URL, params)

    assertContains(response, message)
    assertNotContains(response, "Hammer")


def test_repeated_tag_is_harmless(client, make_product):
    make_product("Hammer", tags=["Steel"])

    assert product_names(client.get(f"{URL}?tag=steel&tag=steel")) == ["Hammer"]


def test_html_is_escaped(client, make_product):
    make_product("<b>Hammer</b>")

    response = client.get(URL, {"q": '"><script>alert(1)</script> hammer'})

    assertNotContains(response, "<script>")
    assertContains(response, "&lt;b&gt;Hammer&lt;/b&gt;")


@pytest.mark.parametrize(
    ("max_results", "text", "last_page"),
    [(30, "30+", 2), (44, "44+", 3), (45, "45 products", 3)],
)
def test_results_are_capped(client, many_products, monkeypatch, max_results, text, last_page):
    monkeypatch.setattr(CappedPaginator, "max_results", max_results)

    response = client.get(URL, {"q": "metal", "page": 9999})

    page = response.context["page"]
    assertContains(response, text)
    assert page.number == last_page
    assert page.end_index() == max_results


def test_count_query_does_not_rank(many_products, django_assert_num_queries):
    products = search_products("metal")
    with django_assert_num_queries(1) as captured:
        assert CappedPaginator(products, 20).count == 45

    sql = captured.captured_queries[0]["sql"].lower()
    assert "ts_rank" not in sql
    assert "limit 1001" in sql


def test_query_count_does_not_grow_with_products(client, make_product, django_assert_num_queries):
    make_product("Pipe", "metal", tags=["Steel"])
    params = {"q": "metal", "category": "tools", "tag": "steel"}
    with django_assert_num_queries(7):
        client.get(URL, params)

    for number in range(15):
        make_product(f"Pipe {number}", "metal", tags=["Steel", f"Tag {number}"])
    with django_assert_num_queries(7):
        client.get(URL, params)
