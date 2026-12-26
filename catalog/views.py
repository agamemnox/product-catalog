from django.shortcuts import render

from .forms import ProductSearchForm
from .pagination import CappedPaginator
from .search import search_products

PRODUCTS_PER_PAGE = 20


def product_list(request):
    form = ProductSearchForm(request.GET)
    context = {"form": form}
    if form.is_valid():
        products = search_products(
            query=form.cleaned_data["q"],
            category=form.cleaned_data["category"],
            tags=form.cleaned_data["tag"],
        )
        paginator = CappedPaginator(products, PRODUCTS_PER_PAGE)
        page = paginator.get_page(request.GET.get("page"))
        context["page"] = page
        context["page_numbers"] = paginator.get_elided_page_range(page.number)
    return render(request, "catalog/product_list.html", context)
