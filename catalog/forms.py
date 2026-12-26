from django import forms

from .models import Category, Tag


class ProductSearchForm(forms.Form):
    """Validates the search page's URL parameters. Categories and tags are given by slug."""

    q = forms.CharField(
        label="Search",
        required=False,
        max_length=200,
        widget=forms.TextInput(attrs={"type": "search", "placeholder": "e.g. cut metal pipe"}),
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        to_field_name="slug",
        required=False,
        empty_label="All categories",
        error_messages={"invalid_choice": "This category doesn't exist."},
    )
    tag = forms.ModelMultipleChoiceField(
        label="Tags (products must have all selected)",
        queryset=Tag.objects.all(),
        to_field_name="slug",
        required=False,
        widget=forms.CheckboxSelectMultiple,
        error_messages={"invalid_choice": "The tag “%(value)s” doesn't exist."},
    )
