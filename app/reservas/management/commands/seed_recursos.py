"""Comando para popular recursos iniciais caso o banco esteja vazio."""
from django.core.management.base import BaseCommand

from reservas.models import Recurso


class Command(BaseCommand):
    help = "Cadastra recursos iniciais padrão se não existirem."

    def handle(self, *args, **options):
        recursos_padrao = [
            ("Sala 01", Recurso.TIPO_SALA, "Sala de reuniões principal - 12 lugares"),
            ("Laboratório de Redes", Recurso.TIPO_LABORATORIO, "Laboratório com 20 estações Linux"),
            ("Projetor Multimídia 01", Recurso.TIPO_EQUIPAMENTO, "Projetor Full HD HDMI"),
        ]
        criados = 0
        for nome, tipo, descricao in recursos_padrao:
            _, created = Recurso.objects.get_or_create(
                nome=nome,
                defaults={"tipo": tipo, "descricao": descricao},
            )
            if created:
                criados += 1

        self.stdout.write(
            self.style.SUCCESS(f"Seed concluído: {criados} recurso(s) criado(s).")
        )
