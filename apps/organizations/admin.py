from django.contrib import admin
from .models import Organization, PurchasingUnit


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("external_code", "name")
    search_fields = ("external_code", "name")
    ordering = ("name",)


@admin.register(PurchasingUnit)
class PurchasingUnitAdmin(admin.ModelAdmin):
    list_display = ("external_code", "name", "organization", "region")
    search_fields = ("external_code", "name", "organization__name")
    list_filter = ("region", "organization")
    list_select_related = ("organization", "region")
    ordering = ("name",)
