from django.urls import include, path
from rest_framework.routers import DefaultRouter, APIRootView
from rest_framework.reverse import reverse

class ResourceRoot(APIRootView):
    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        for name in ("region-list", "purchasing-unit-list", "status-list", "health"):
            response.data[name] = reverse(name, request=request, format=kwargs.get("format"))
        return response

class ResourceRouter(DefaultRouter):
    APIRootView = ResourceRoot
from config import api

router = ResourceRouter()
router.register("tenders", api.TenderViewSet, basename="tender")
router.register("organizations", api.OrganizationViewSet, basename="organization")
router.register("categories", api.CategoryViewSet, basename="category")
router.register("products", api.ProductViewSet, basename="product")
urlpatterns = [
    path("regions/", api.RegionList.as_view(), name="region-list"),
    path("purchasing-units/", api.PurchasingUnitList.as_view(), name="purchasing-unit-list"),
    path("statuses/", api.StatusList.as_view(), name="status-list"),
    path("health/", api.health, name="health"),
    path("", include(router.urls)),
]
