from django.contrib import admin
from .models import Tender, TenderItem, TenderStatus


@admin.register(TenderStatus)
class TenderStatusAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("name", "code")
    ordering = ("code",)


class TenderItemInline(admin.TabularInline):
    model = TenderItem
    extra = 0
    autocomplete_fields = ("product",)
    show_change_link = True

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("product")


@admin.register(Tender)
class TenderAdmin(admin.ModelAdmin):
    list_display = ("external_code", "name", "status", "purchasing_unit", "closing_date")
    search_fields = ("external_code", "name", "purchasing_unit__name")
    list_filter = ("status", "tender_type", "purchasing_unit__region")
    list_select_related = ("status", "purchasing_unit")
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "updated_at")
    inlines = (TenderItemInline,)


@admin.register(TenderItem)
class TenderItemAdmin(admin.ModelAdmin):
    list_display = ("tender", "sequence", "product", "quantity", "unit_of_measure")
    search_fields = ("tender__external_code", "product__name", "product__external_code")
    list_filter = ("product__category",)
    list_select_related = ("tender", "product")
    ordering = ("tender", "sequence")
    autocomplete_fields = ("tender", "product")
