from django.db import models


class TenderStatus(models.Model):
    code = models.PositiveIntegerField(unique=True)
    name = models.CharField(max_length=200)

    def __str__(self):
        return self.name


class Tender(models.Model):
    external_code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=500)
    description = models.TextField(blank=True)
    purchasing_unit = models.ForeignKey("organizations.PurchasingUnit", on_delete=models.PROTECT, related_name="tenders")
    status = models.ForeignKey(TenderStatus, on_delete=models.PROTECT, related_name="tenders")
    tender_type = models.CharField(max_length=200, blank=True, db_index=True)
    currency = models.CharField(max_length=50, blank=True)
    estimated_amount = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    publication_date = models.DateTimeField(null=True, blank=True)
    closing_date = models.DateTimeField(null=True, blank=True, db_index=True)
    award_date = models.DateTimeField(null=True, blank=True)
    estimated_award_date = models.DateTimeField(null=True, blank=True)
    funding_source = models.TextField(blank=True)
    is_renewable = models.BooleanField(null=True, blank=True)
    raw_data = models.JSONField(null=True, blank=True, help_text="Store only relevant source data without unnecessary personal information.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.external_code} - {self.name}"


class TenderItem(models.Model):
    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT, related_name="tender_items")
    sequence = models.PositiveIntegerField()
    description = models.TextField(blank=True)
    quantity = models.DecimalField(max_digits=20, decimal_places=4, null=True, blank=True)
    unit_of_measure = models.CharField(max_length=100, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tender", "sequence"], name="unique_tender_item_sequence")]

    def __str__(self):
        return f"{self.tender.external_code} - {self.sequence}"
