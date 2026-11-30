from care.emr.api.viewsets.base import (
    EMRBaseViewSet,
    EMRListMixin,
    EMRRetrieveMixin,
)
from care.emr.models.scheduling.booking import TokenBooking
from care.security.authorization import AuthorizationController
from django_filters import rest_framework as filters
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import IsAuthenticated

from care_notifications.common.types import ResourceType
from care_notifications.models.outbound_notification import OutboundNotification
from care_notifications.resources.outbound_notification.spec import (
    OutboundNotificationListSpec,
)


class OutboundNotificationFilters(filters.FilterSet):
    event_type = filters.CharFilter(lookup_expr="iexact")
    resource_type = filters.CharFilter(lookup_expr="iexact")
    resource_id = filters.UUIDFilter()


class OutboundNotificationViewSet(EMRListMixin, EMRRetrieveMixin, EMRBaseViewSet):
    database_model = OutboundNotification
    pydantic_model = OutboundNotificationListSpec
    pydantic_read_model = OutboundNotificationListSpec
    pydantic_retrieve_model = OutboundNotificationListSpec
    filterset_class = OutboundNotificationFilters
    filter_backends = [filters.DjangoFilterBackend, OrderingFilter]
    ordering_fields = ["created_date", "sent_at"]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        facilities = AuthorizationController.call("get_notification_admin_facilities", self.request.user)
        if facilities is None:
            return queryset
        if not facilities:
            raise PermissionDenied("You do not have permission to view these notifications")
        bookings = TokenBooking.objects.filter(
            token_slot__resource__facility__external_id__in=facilities
        ).values("external_id")
        return queryset.filter(resource_type=ResourceType.booking.value, resource_id__in=bookings)

