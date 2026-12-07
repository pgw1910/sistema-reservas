"""Testes automatizados para o Sistema de Reservas e métricas."""
from datetime import date, time
from unittest.mock import patch

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from .metrics import (
    aplicacao_erros_total,
    reservas_canceladas_total,
    reservas_concluidas_total,
    reservas_conflitantes_total,
    reservas_criadas_total,
)
from .models import Recurso, Reserva


class SistemaReservasTests(TestCase):
    def setUp(self):
        self.recurso = Recurso.objects.create(
            nome="Sala 01",
            tipo=Recurso.TIPO_SALA,
            descricao="Sala padrão",
        )

    def test_criar_recurso(self):
        resp = self.client.post(
            reverse("reservas:criar_recurso"),
            {"nome": "Lab 02", "tipo": Recurso.TIPO_LABORATORIO, "descricao": "Lab"},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Recurso.objects.filter(nome="Lab 02").exists())

    def test_criar_reserva_valida_e_conflito(self):
        antes_criadas = reservas_criadas_total._value.get()
        antes_conflitos = reservas_conflitantes_total._value.get()

        payload = {
            "recurso": self.recurso.id,
            "responsavel": "João Silva",
            "data": "2026-11-25",
            "hora_inicio": "14:00",
            "hora_fim": "15:00",
        }
        resp1 = self.client.post(reverse("reservas:criar_reserva"), payload)
        self.assertEqual(resp1.status_code, 302)
        self.assertEqual(Reserva.objects.count(), 1)
        self.assertEqual(reservas_criadas_total._value.get(), antes_criadas + 1)

        # Tentativa conflitante (14:30 às 15:30)
        payload_conflito = {**payload, "hora_inicio": "14:30", "hora_fim": "15:30"}
        resp2 = self.client.post(reverse("reservas:criar_reserva"), payload_conflito)
        self.assertEqual(resp2.status_code, 302)
        self.assertEqual(Reserva.objects.count(), 1)
        self.assertEqual(reservas_conflitantes_total._value.get(), antes_conflitos + 1)

    def test_cancelar_e_finalizar_reserva(self):
        r1 = Reserva.objects.create(
            recurso=self.recurso,
            responsavel="Maria",
            data=date(2026, 11, 25),
            hora_inicio=time(9, 0),
            hora_fim=time(10, 0),
        )
        r2 = Reserva.objects.create(
            recurso=self.recurso,
            responsavel="Carlos",
            data=date(2026, 11, 25),
            hora_inicio=time(10, 0),
            hora_fim=time(11, 0),
        )

        antes_canc = reservas_canceladas_total._value.get()
        antes_conc = reservas_concluidas_total._value.get()

        self.client.post(reverse("reservas:cancelar_reserva", args=[r1.id]))
        self.client.post(reverse("reservas:finalizar_reserva", args=[r2.id]))

        r1.refresh_from_db()
        r2.refresh_from_db()
        self.assertEqual(r1.status, Reserva.STATUS_CANCELADA)
        self.assertEqual(r2.status, Reserva.STATUS_FINALIZADA)
        self.assertEqual(reservas_canceladas_total._value.get(), antes_canc + 1)
        self.assertEqual(reservas_concluidas_total._value.get(), antes_conc + 1)

    def test_simular_erro(self):
        antes_erros = aplicacao_erros_total._value.get()
        resp = self.client.get(reverse("reservas:simular_erro"))
        self.assertEqual(resp.status_code, 500)
        self.assertEqual(aplicacao_erros_total._value.get(), antes_erros + 1)

    @patch("reservas.views.time.sleep", return_value=None)
    def test_simular_lentidao(self, mock_sleep):
        resp = self.client.get(reverse("reservas:simular_lentidao"))
        self.assertEqual(resp.status_code, 200)
        mock_sleep.assert_called_once_with(3.0)

    def test_metrics_e_health(self):
        health_resp = self.client.get(reverse("reservas:health"))
        self.assertEqual(health_resp.status_code, 200)
        self.assertEqual(
            health_resp.json().get("observability_reference"),
            settings.OBSERVABILITY_REFERENCE,
        )

        metrics_resp = self.client.get("/metrics")
        self.assertEqual(metrics_resp.status_code, 200)
        body = metrics_resp.content.decode("utf-8")
        self.assertIn("reservas_criadas_total", body)
        self.assertIn("reservas_conflitantes_total", body)
        self.assertIn("aplicacao_erros_total", body)
