from rest_framework import serializers

from accounts.models import User

from .models import Incident

TEXT_MAX_LENGTH = 3000

INCIDENT_FIELDS = [
    "id",
    "title",
    "description",
    "reporter",
    "status",
    "severity",
    "internal_notes",
    "created_at",
    "updated_at",
]

# API3 (BOPLA): campos que puede ver un empleado (sin internal_notes).
EMPLOYEE_FIELDS = [field for field in INCIDENT_FIELDS if field != "internal_notes"]


class HideInternalNotesForEmployeeMixin:
    """Quita internal_notes de cualquier respuesta dirigida a un empleado."""

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if getattr(user, "role", None) == User.Role.EMPLOYEE:
            data.pop("internal_notes", None)
        return data


class IncidentCreateSerializer(HideInternalNotesForEmployeeMixin, serializers.ModelSerializer):
    reporter = serializers.SlugRelatedField(slug_field="username", read_only=True)
    description = serializers.CharField(max_length=TEXT_MAX_LENGTH)

    class Meta:
        model = Incident
        fields = INCIDENT_FIELDS
        read_only_fields = [
            "id",
            "status",
            "severity",
            "internal_notes",
            "created_at",
            "updated_at",
        ]


class IncidentUpdateSerializer(serializers.ModelSerializer):
    reporter = serializers.SlugRelatedField(slug_field="username", read_only=True)
    internal_notes = serializers.CharField(
        max_length=TEXT_MAX_LENGTH, allow_blank=True, required=False
    )

    class Meta:
        model = Incident
        fields = INCIDENT_FIELDS
        read_only_fields = [
            "id",
            "title",
            "description",
            "created_at",
            "updated_at",
        ]


class IncidentReadSerializer(HideInternalNotesForEmployeeMixin, serializers.ModelSerializer):
    reporter = serializers.SlugRelatedField(slug_field="username", read_only=True)

    class Meta:
        model = Incident
        fields = EMPLOYEE_FIELDS
        read_only_fields = EMPLOYEE_FIELDS
