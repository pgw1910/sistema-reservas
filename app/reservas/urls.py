from django.urls import path

from . import views

app_name = "reservas"

urlpatterns = [
    path("", views.index, name="index"),
    path("recursos/criar/", views.criar_recurso, name="criar_recurso"),
    path("reservas/criar/", views.criar_reserva, name="criar_reserva"),
    path("reservas/<int:reserva_id>/cancelar/", views.cancelar_reserva, name="cancelar_reserva"),
    path("reservas/<int:reserva_id>/finalizar/", views.finalizar_reserva, name="finalizar_reserva"),
    path("simular-erro/", views.simular_erro, name="simular_erro"),
    path("simular-lentidao/", views.simular_lentidao, name="simular_lentidao"),
    path("health/", views.health, name="health"),
]
