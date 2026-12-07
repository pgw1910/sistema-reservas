from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Recurso",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "nome",
                    models.CharField(
                        max_length=100, unique=True, verbose_name="Nome do recurso"
                    ),
                ),
                (
                    "tipo",
                    models.CharField(
                        choices=[
                            ("SALA", "Sala"),
                            ("LABORATORIO", "Laboratório"),
                            ("EQUIPAMENTO", "Equipamento"),
                            ("OUTRO", "Outro"),
                        ],
                        default="SALA",
                        max_length=20,
                        verbose_name="Tipo",
                    ),
                ),
                (
                    "descricao",
                    models.CharField(
                        blank=True, max_length=255, verbose_name="Descrição"
                    ),
                ),
                (
                    "ativo",
                    models.BooleanField(
                        default=True, verbose_name="Disponível para reserva"
                    ),
                ),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "verbose_name": "Recurso",
                "verbose_name_plural": "Recursos",
                "ordering": ["nome"],
            },
        ),
        migrations.CreateModel(
            name="Reserva",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "responsavel",
                    models.CharField(max_length=120, verbose_name="Responsável"),
                ),
                ("data", models.DateField(verbose_name="Data da reserva")),
                ("hora_inicio", models.TimeField(verbose_name="Hora de início")),
                ("hora_fim", models.TimeField(verbose_name="Hora de término")),
                (
                    "observacao",
                    models.CharField(
                        blank=True, max_length=255, verbose_name="Observação"
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("ATIVA", "Ativa"),
                            ("CANCELADA", "Cancelada"),
                            ("FINALIZADA", "Finalizada"),
                        ],
                        default="ATIVA",
                        max_length=15,
                        verbose_name="Status",
                    ),
                ),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
                ("atualizado_em", models.DateTimeField(auto_now=True)),
                (
                    "recurso",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="reservas",
                        to="reservas.recurso",
                        verbose_name="Recurso",
                    ),
                ),
            ],
            options={
                "verbose_name": "Reserva",
                "verbose_name_plural": "Reservas",
                "ordering": ["-data", "hora_inicio"],
            },
        ),
    ]
