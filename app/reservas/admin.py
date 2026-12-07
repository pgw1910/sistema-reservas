from django.contrib import admin

from .models import Recurso, Reserva


@admin.register(Recurso)
class RecursoAdmin(admin.ModelAdmin):
    list_display = ("nome", "tipo", "ativo", "criado_em")
    list_filter = ("tipo", "ativo")
    search_fields = ("nome",)


@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = ("recurso", "responsavel", "data", "hora_inicio", "hora_fim", "status")
    list_filter = ("status", "data", "recurso")
    search_fields = ("responsavel", "recurso__nome")
