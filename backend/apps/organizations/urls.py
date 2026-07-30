from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import DocumentViewSet, OrganizationMembershipViewSet, OrganizationViewSet

router = DefaultRouter()
router.register(r"", OrganizationViewSet, basename="organization")

membership_list = OrganizationMembershipViewSet.as_view(
    {"get": "list", "post": "create"}
)
membership_detail = OrganizationMembershipViewSet.as_view(
    {"get": "retrieve", "patch": "partial_update", "put": "update", "delete": "destroy"}
)

urlpatterns = [
    path(
        "<int:organization_pk>/members/",
        membership_list,
        name="organization-members-list",
    ),
    path(
        "<int:organization_pk>/members/<int:pk>/",
        membership_detail,
        name="organization-members-detail",
    ),
    path(
        "<int:organization_pk>/documents/",
        DocumentViewSet.as_view({"get": "list", "post": "create"}),
        name="organization-documents-list",
    ),
    path(
        "<int:organization_pk>/documents/<int:pk>/",
        DocumentViewSet.as_view(
            {"get": "retrieve", "patch": "partial_update", "put": "update", "delete": "destroy"}
        ),
        name="organization-documents-detail",
    ),
    path(
        "<int:organization_pk>/documents/<int:pk>/move/",
        DocumentViewSet.as_view({"patch": "move"}),
        name="organization-documents-move",
    ),
    path("", include(router.urls)),
]
