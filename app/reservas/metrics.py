"""Métricas customizadas do Sistema de Reservas para Prometheus."""
from prometheus_client import Counter, Gauge

reservas_criadas_total = Counter(
    "reservas_criadas_total",
    "Total de reservas criadas com sucesso",
)

reservas_canceladas_total = Counter(
    "reservas_canceladas_total",
    "Total de reservas canceladas",
)

reservas_conflitantes_total = Counter(
    "reservas_conflitantes_total",
    "Total de tentativas de reserva bloqueadas por conflito de horário",
)

reservas_concluidas_total = Counter(
    "reservas_concluidas_total",
    "Total de reservas finalizadas/concluídas",
)

aplicacao_erros_total = Counter(
    "aplicacao_erros_total",
    "Total de erros registrados na aplicação",
)

reservas_ativas_atual = Gauge(
    "reservas_ativas_atual",
    "Quantidade atual de reservas com status ATIVA",
)
