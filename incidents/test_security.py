"""Pruebas de seguridad de NovaShield API (API1, API3, API5 y autenticación)."""
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from incidents.models import Incident

PASSWORD = "Prueba-Segura-2026!"
TOKEN_URL = reverse("token_obtain_pair")
LIST_URL = reverse("incident-list")


def detail_url(pk):
    return reverse("incident-detail", args=[pk])


class NovaShieldSecurityTests(APITestCase):
    def setUp(self):
        self.emp1 = User.objects.create_user("emp_a", password=PASSWORD, role=User.Role.EMPLOYEE)
        self.emp2 = User.objects.create_user("emp_b", password=PASSWORD, role=User.Role.EMPLOYEE)
        self.analyst = User.objects.create_user("ana_a", password=PASSWORD, role=User.Role.ANALYST)
        self.own = Incident.objects.create(
            title="Propio", description="d", reporter=self.emp1, internal_notes="nota interna"
        )
        self.other = Incident.objects.create(
            title="Ajeno", description="d", reporter=self.emp2, internal_notes="nota interna"
        )

    def login(self, user):
        response = self.client.post(
            TOKEN_URL, {"username": user.username, "password": PASSWORD}, format="json"
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

    # API1 - BOLA
    def test_api1_empleado_solo_lista_sus_incidentes(self):
        self.login(self.emp1)
        response = self.client.get(LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([i["id"] for i in response.data], [self.own.id])

    def test_api1_empleado_no_lee_incidente_ajeno(self):
        self.login(self.emp1)
        response = self.client.get(detail_url(self.other.id))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_api1_empleado_no_modifica_incidente_ajeno(self):
        self.login(self.emp1)
        response = self.client.patch(detail_url(self.other.id), {"status": "CLOSED"}, format="json")
        self.assertIn(response.status_code, (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND))
        self.other.refresh_from_db()
        self.assertEqual(self.other.status, Incident.Status.OPEN)

    # API3 - BOPLA
    def test_api3_empleado_no_recibe_internal_notes(self):
        self.login(self.emp1)
        self.assertNotIn("internal_notes", self.client.get(detail_url(self.own.id)).data)
        self.assertNotIn("internal_notes", self.client.get(LIST_URL).data[0])
        created = self.client.post(LIST_URL, {"title": "t", "description": "d"}, format="json")
        self.assertNotIn("internal_notes", created.data)

    def test_api3_analista_si_recibe_internal_notes(self):
        self.login(self.analyst)
        self.assertIn("internal_notes", self.client.get(detail_url(self.own.id)).data)

    # API5 - BFLA
    def test_api5_empleado_no_gestiona_su_propio_incidente(self):
        self.login(self.emp1)
        response = self.client.patch(detail_url(self.own.id), {"status": "CLOSED"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.own.refresh_from_db()
        self.assertEqual(self.own.status, Incident.Status.OPEN)

    def test_api5_analista_si_gestiona_incidentes(self):
        self.login(self.analyst)
        response = self.client.patch(
            detail_url(self.other.id), {"status": "IN_PROGRESS"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    # Autenticación
    def test_sin_token_responde_401(self):
        self.assertEqual(self.client.get(LIST_URL).status_code, status.HTTP_401_UNAUTHORIZED)
