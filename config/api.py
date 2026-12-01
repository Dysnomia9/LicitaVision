from django.db import DatabaseError, connection
from django.db.models import F, Prefetch
from rest_framework import filters, generics, serializers, viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiResponse
from apps.tenders.models import Tender, TenderItem, TenderStatus
from apps.tenders.api.serializers import TenderListSerializer, TenderDetailSerializer, StatusSerializer
from apps.tenders.api.filters import TenderFilter
from apps.geography.models import Region
from apps.geography.api.serializers import RegionSerializer
from apps.organizations.models import Organization, PurchasingUnit
from apps.organizations.api.serializers import OrganizationSerializer, PurchasingUnitSerializer
from apps.catalog.models import Category, Product
from apps.catalog.api.serializers import CategorySerializer, ProductSerializer

class StableOrderingFilter(filters.OrderingFilter):
    def filter_queryset(self, request, queryset, view):
        ordering = self.get_ordering(request, queryset, view) or ("-publication_date",)
        expressions = [F(field.lstrip("-")).desc(nulls_last=True) if field.startswith("-") else F(field).asc(nulls_last=True) for field in ordering]
        return queryset.order_by(*expressions, "pk")

@extend_schema_view(list=extend_schema(tags=["Licitaciones"]), retrieve=extend_schema(tags=["Licitaciones"]))
class TenderViewSet(viewsets.ReadOnlyModelViewSet):
    lookup_field = "external_code"
    serializer_class = TenderListSerializer
    filter_backends = (DjangoFilterBackend, filters.SearchFilter, StableOrderingFilter)
    filterset_class = TenderFilter
    search_fields = ("external_code", "name", "description", "purchasing_unit__organization__name", "purchasing_unit__name", "items__product__name", "items__product__category__name")
    ordering_fields = ("name", "external_code", "publication_date", "closing_date", "estimated_amount", "updated_at")
    ordering = ("-publication_date",)
    def get_queryset(self):
        qs = Tender.objects.select_related("status", "purchasing_unit__organization", "purchasing_unit__region")
        if self.action == "retrieve":
            qs = qs.prefetch_related(Prefetch("items", queryset=TenderItem.objects.select_related("product__category").order_by("sequence")))
        return qs
    def get_serializer_class(self):
        return TenderDetailSerializer if self.action == "retrieve" else TenderListSerializer

@extend_schema_view(list=extend_schema(tags=["Geograf?a"]))
class RegionList(generics.ListAPIView):
    queryset = Region.objects.order_by("name", "pk")
    serializer_class = RegionSerializer

@extend_schema_view(list=extend_schema(tags=["Organismos"]), retrieve=extend_schema(tags=["Organismos"]))
class OrganizationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Organization.objects.order_by("name", "pk")
    serializer_class = OrganizationSerializer
    lookup_field = "external_code"
    filter_backends = (filters.SearchFilter,)
    search_fields = ("name", "external_code")

@extend_schema_view(list=extend_schema(tags=["Organismos"]))
class PurchasingUnitList(generics.ListAPIView):
    queryset = PurchasingUnit.objects.select_related("organization", "region").order_by("name", "pk")
    serializer_class = PurchasingUnitSerializer
    filter_backends = (DjangoFilterBackend, filters.SearchFilter)
    filterset_fields = {"organization__external_code": ["exact"], "region": ["exact"], "commune": ["icontains"]}
    search_fields = ("name", "external_code")

@extend_schema_view(list=extend_schema(tags=["Cat?logo"]), retrieve=extend_schema(tags=["Cat?logo"]))
class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.order_by("name", "pk")
    serializer_class = CategorySerializer
    lookup_field = "external_code"
    filter_backends = (filters.SearchFilter,)
    search_fields = ("name", "external_code")

@extend_schema_view(list=extend_schema(tags=["Cat?logo"]), retrieve=extend_schema(tags=["Cat?logo"]))
class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.select_related("category").order_by("name", "pk")
    serializer_class = ProductSerializer
    lookup_field = "external_code"
    filter_backends = (DjangoFilterBackend, filters.SearchFilter)
    filterset_fields = {"category__external_code": ["exact"]}
    search_fields = ("name", "external_code")

@extend_schema_view(list=extend_schema(tags=["Estados"]))
class StatusList(generics.ListAPIView):
    queryset = TenderStatus.objects.order_by("code")
    serializer_class = StatusSerializer

class HealthSerializer(serializers.Serializer):
    status = serializers.CharField()
    database = serializers.CharField()

@extend_schema(tags=["Sistema"], responses={200: HealthSerializer, 503: HealthSerializer})
@api_view(["GET"])
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return Response({"status": "unhealthy", "database": "unavailable"}, status=503)
    return Response({"status": "healthy", "database": "available"})
