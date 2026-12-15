from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from accounts.models import User

from .models import Incident
from .permissions import IsAnalystOrAdminForUpdate
from .serializers import (
    IncidentCreateSerializer,
    IncidentReadSerializer,
    IncidentUpdateSerializer,
)


class IncidentViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    # Solo se exponen los métodos necesarios (sin PUT ni DELETE).
    http_method_names = ["get", "post", "patch", "head", "options"]
    # API5: autenticación obligatoria y gestión reservada a analista/administrador.
    permission_classes = [IsAuthenticated, IsAnalystOrAdminForUpdate]

    def get_queryset(self):
        queryset = Incident.objects.select_related("reporter").order_by("id")
        user = self.request.user
        # API1 (BOLA): el empleado solo puede ver y usar sus propios incidentes.
        if user.role == User.Role.EMPLOYEE:
            return queryset.filter(reporter=user)
        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return IncidentCreateSerializer
        if self.action == "partial_update":
            return IncidentUpdateSerializer
        # API3 (BOPLA): el empleado recibe una vista sin internal_notes.
        if self.request.user.role == User.Role.EMPLOYEE:
            return IncidentReadSerializer
        return IncidentCreateSerializer

    def perform_create(self, serializer):
        serializer.save(
            reporter=self.request.user,
            status=Incident.Status.OPEN,
            severity=Incident.Severity.LOW,
            internal_notes="",
        )
