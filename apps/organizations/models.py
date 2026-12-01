from django.db import models


class Organization(models.Model):
    external_code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=500)

    def __str__(self):
        return self.name


class PurchasingUnit(models.Model):
    external_code = models.CharField(max_length=100)
    organization = models.ForeignKey("organizations.Organization", on_delete=models.PROTECT, related_name="purchasing_units")
    region = models.ForeignKey("geography.Region", on_delete=models.PROTECT, related_name="purchasing_units", null=True, blank=True)
    name = models.CharField(max_length=500)
    rut = models.CharField(max_length=20, blank=True)
    address = models.CharField(max_length=500, blank=True)
    commune = models.CharField(max_length=200, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "external_code"], name="unique_unit_per_organization")]

    def __str__(self):
        return self.name
