"""Modelos de domínio para Recursos e Reservas."""
from django.db import models


class Recurso(models.Model):
    """Representa um recurso reservável (sala, laboratório ou equipamento)."""

    TIPO_SALA = "SALA"
    TIPO_LABORATORIO = "LABORATORIO"
    TIPO_EQUIPAMENTO = "EQUIPAMENTO"
    TIPO_OUTRO = "OUTRO"

    TIPO_CHOICES = [
        (TIPO_SALA, "Sala"),
        (TIPO_LABORATORIO, "Laboratório"),
        (TIPO_EQUIPAMENTO, "Equipamento"),
        (TIPO_OUTRO, "Outro"),
    ]

    nome = models.CharField("Nome do recurso", max_length=100, unique=True)
    tipo = models.CharField("Tipo", max_length=20, choices=TIPO_CHOICES, default=TIPO_SALA)
    descricao = models.CharField("Descrição", max_length=255, blank=True)
    ativo = models.BooleanField("Disponível para reserva", default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "Recurso"
        verbose_name_plural = "Recursos"

    def __str__(self) -> str:
        return f"{self.nome} ({self.get_tipo_display()})"


class Reserva(models.Model):
    """Representa uma reserva de recurso em data e faixa de horário específicas."""

    STATUS_ATIVA = "ATIVA"
    STATUS_CANCELADA = "CANCELADA"
    STATUS_FINALIZADA = "FINALIZADA"

    STATUS_CHOICES = [
        (STATUS_ATIVA, "Ativa"),
        (STATUS_CANCELADA, "Cancelada"),
        (STATUS_FINALIZADA, "Finalizada"),
    ]

    recurso = models.ForeignKey(
        Recurso,
        on_delete=models.CASCADE,
        related_name="reservas",
        verbose_name="Recurso",
    )
    responsavel = models.CharField("Responsável", max_length=120)
    data = models.DateField("Data da reserva")
    hora_inicio = models.TimeField("Hora de início")
    hora_fim = models.TimeField("Hora de término")
    observacao = models.CharField("Observação", max_length=255, blank=True)
    status = models.CharField(
        "Status",
        max_length=15,
        choices=STATUS_CHOICES,
        default=STATUS_ATIVA,
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-data", "hora_inicio"]
        verbose_name = "Reserva"
        verbose_name_plural = "Reservas"

    def __str__(self) -> str:
        return (
            f"{self.recurso.nome} - {self.responsavel} "
            f"({self.data:%d/%m/%Y} {self.hora_inicio:%H:%M}-{self.hora_fim:%H:%M})"
        )

    @classmethod
    def existe_conflito(cls, recurso, data, hora_inicio, hora_fim) -> bool:
        """Verifica se há outra reserva ativa sobrepondo o mesmo recurso, data e horário."""
        return cls.objects.filter(
            recurso=recurso,
            data=data,
            status=cls.STATUS_ATIVA,
            hora_inicio__lt=hora_fim,
            hora_fim__gt=hora_inicio,
        ).exists()
