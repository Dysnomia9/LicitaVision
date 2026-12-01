import django_filters as filters
from django import forms
from django.utils import timezone
from django.db.models import Exists, OuterRef
from apps.tenders.models import Tender, TenderItem

class StrictBooleanFilter(filters.BooleanFilter):
    field_class = forms.TypedChoiceField
    def __init__(self, *args, **kwargs):
        kwargs.update(choices=(("true", "true"), ("false", "false")), coerce=lambda value: value == "true", empty_value=None)
        super().__init__(*args, **kwargs)

class TenderFilterForm(forms.Form):
    def clean(self):
        data = super().clean()
        for low, high in (("min_amount", "max_amount"), ("published_from", "published_to"), ("closing_from", "closing_to")):
            if data.get(low) is not None and data.get(high) is not None and data[low] > data[high]:
                raise forms.ValidationError(f"{low} debe ser menor o igual a {high}.")
        if (data.get("min_amount") is not None or data.get("max_amount") is not None) and not data.get("currency"):
            raise forms.ValidationError("Los filtros de monto requieren currency.")
        return data

class TenderFilter(filters.FilterSet):
    region = filters.NumberFilter(field_name="purchasing_unit__region_id")
    region_name = filters.CharFilter(field_name="purchasing_unit__region__name", lookup_expr="icontains")
    commune = filters.CharFilter(field_name="purchasing_unit__commune", lookup_expr="icontains")
    organization = filters.CharFilter(field_name="purchasing_unit__organization__external_code")
    status = filters.NumberFilter(field_name="status__code")
    tender_type = filters.CharFilter(lookup_expr="iexact")
    category = filters.CharFilter(method="filter_category")
    product = filters.CharFilter(method="filter_product")
    currency = filters.CharFilter(lookup_expr="iexact")
    min_amount = filters.NumberFilter(field_name="estimated_amount", lookup_expr="gte")
    max_amount = filters.NumberFilter(field_name="estimated_amount", lookup_expr="lte")
    published_from = filters.DateFilter(field_name="publication_date", lookup_expr="date__gte")
    published_to = filters.DateFilter(field_name="publication_date", lookup_expr="date__lte")
    closing_from = filters.DateFilter(field_name="closing_date", lookup_expr="date__gte")
    closing_to = filters.DateFilter(field_name="closing_date", lookup_expr="date__lte")
    is_renewable = StrictBooleanFilter()
    is_open = StrictBooleanFilter(method="filter_open")

    def filter_category(self, qs, name, value):
        return qs.filter(Exists(TenderItem.objects.filter(tender=OuterRef("pk"), product__category__external_code=value)))
    def filter_product(self, qs, name, value):
        return qs.filter(Exists(TenderItem.objects.filter(tender=OuterRef("pk"), product__external_code=value)))
    def filter_open(self, qs, name, value):
        # Only classify published tenders with a known deadline.
        qs = qs.filter(status__name__iexact="Publicada", closing_date__isnull=False)
        return qs.filter(closing_date__gt=timezone.now()) if value else qs.filter(closing_date__lte=timezone.now())
    class Meta:
        model = Tender
        fields = []
        form = TenderFilterForm
