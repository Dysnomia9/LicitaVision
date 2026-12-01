from django.contrib import admin
from .models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("external_code", "name")
    search_fields = ("external_code", "name")
    ordering = ("external_code",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("external_code", "name", "category")
    search_fields = ("external_code", "name", "category__name")
    list_filter = ("category",)
    list_select_related = ("category",)
    ordering = ("name",)
