from rest_framework import serializers
from apps.organizations.models import Organization, PurchasingUnit
from apps.geography.api.serializers import RegionSerializer

class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ("external_code", "name")

class PurchasingUnitSerializer(serializers.ModelSerializer):
    organization = OrganizationSerializer(read_only=True)
    region = RegionSerializer(read_only=True)
    class Meta:
        model = PurchasingUnit
        fields = ("external_code", "name", "organization", "region", "address", "commune")
