from rest_framework import serializers
from apps.tenders.models import Tender, TenderItem, TenderStatus
from apps.organizations.api.serializers import OrganizationSerializer, PurchasingUnitSerializer
from apps.catalog.api.serializers import ProductSerializer

class StatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenderStatus
        fields = ("code", "name")

class UnitSummarySerializer(serializers.Serializer):
    external_code = serializers.CharField()
    name = serializers.CharField()

class TenderItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    class Meta:
        model = TenderItem
        fields = ("sequence", "description", "product", "quantity", "unit_of_measure")

class TenderListSerializer(serializers.ModelSerializer):
    status = StatusSerializer(read_only=True)
    organization = OrganizationSerializer(source="purchasing_unit.organization", read_only=True)
    purchasing_unit = UnitSummarySerializer(read_only=True)
    region = serializers.CharField(source="purchasing_unit.region.name", read_only=True, allow_null=True, default=None)
    commune = serializers.CharField(source="purchasing_unit.commune", read_only=True)
    class Meta:
        model = Tender
        fields = ("external_code", "name", "status", "tender_type", "organization", "purchasing_unit", "region", "commune", "currency", "estimated_amount", "publication_date", "closing_date", "estimated_award_date", "is_renewable")

class TenderDetailSerializer(TenderListSerializer):
    purchasing_unit = PurchasingUnitSerializer(read_only=True)
    items = TenderItemSerializer(many=True, read_only=True)
    class Meta(TenderListSerializer.Meta):
        fields = TenderListSerializer.Meta.fields + ("description", "funding_source", "award_date", "items", "created_at", "updated_at")
