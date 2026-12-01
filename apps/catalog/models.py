from django.db import models


class Category(models.Model):
    external_code = models.CharField(max_length=100, unique=True)
    name = models.TextField()

    def __str__(self):
        return self.name


class Product(models.Model):
    external_code = models.CharField(max_length=100, unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=500)

    def __str__(self):
        return self.name
