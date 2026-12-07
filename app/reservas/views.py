"""Views, regras de negócio, logs e cenários de observabilidade."""
import logging
import time
from datetime import date, time as dt_time

from django.conf import settings
from django.contrib import messages
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .metrics import (
    aplicacao_erros_total,
    reservas_ativas_atual,
    reservas_canceladas_total,
    reservas_concluidas_total,
    reservas_conflitantes_total,
    reservas_criadas_total,
)
from .models import Recurso, Reserva

logger = logging.getLogger("reservas")


def _atualizar_gauge_ativas() -> None:
    """Atualiza o gauge de reservas ativas com base no banco."""
    reservas_ativas_atual.set(Reserva.objects.filter(status=Reserva.STATUS_ATIVA).count())


def index(request):
    """Página principal: listagem de reservas, recursos e formulários."""
    recursos = Recurso.objects.filter(ativo=True)
    reservas = Reserva.objects.select_related("recurso").all()

    status_filtro = request.GET.get("status", "").strip()
    recurso_filtro = request.GET.get("recurso", "").strip()

    if status_filtro:
        reservas = reservas.filter(status=status_filtro)
    if recurso_filtro:
        reservas = reservas.filter(recurso_id=recurso_filtro)

    _atualizar_gauge_ativas()

    context = {
        "recursos": recursos,
        "todos_recursos": Recurso.objects.all(),
        "reservas": reservas,
        "status_filtro": status_filtro,
        "recurso_filtro": recurso_filtro,
        "tipo_choices": Recurso.TIPO_CHOICES,
        "status_choices": Reserva.STATUS_CHOICES,
    }
    return render(request, "reservas/index.html", context)


@require_POST
def criar_recurso(request):
    """Cadastra um novo recurso disponível para reserva."""
    nome = request.POST.get("nome", "").strip()
    tipo = request.POST.get("tipo", Recurso.TIPO_SALA).strip()
    descricao = request.POST.get("descricao", "").strip()

    if not nome:
        messages.error(request, "Informe o nome do recurso.")
        return redirect("reservas:index")

    if Recurso.objects.filter(nome__iexact=nome).exists():
        messages.error(request, f"Já existe um recurso cadastrado com o nome '{nome}'.")
        return redirect("reservas:index")

    recurso = Recurso.objects.create(nome=nome, tipo=tipo, descricao=descricao)
    logger.info("Recurso cadastrado: id=%s nome='%s' tipo=%s", recurso.id, recurso.nome, recurso.tipo)
    messages.success(request, f"Recurso '{recurso.nome}' cadastrado com sucesso!")
    return redirect("reservas:index")


@require_POST
def criar_reserva(request):
    """Cria uma nova reserva validando horário e conflitos."""
    recurso_id = request.POST.get("recurso")
    responsavel = request.POST.get("responsavel", "").strip()
    data_str = request.POST.get("data", "").strip()
    hora_inicio_str = request.POST.get("hora_inicio", "").strip()
    hora_fim_str = request.POST.get("hora_fim", "").strip()
    observacao = request.POST.get("observacao", "").strip()

    if not all([recurso_id, responsavel, data_str, hora_inicio_str, hora_fim_str]):
        messages.error(request, "Preencha todos os campos obrigatórios da reserva.")
        return redirect("reservas:index")

    recurso = get_object_or_404(Recurso, pk=recurso_id, ativo=True)

    try:
        data_reserva = date.fromisoformat(data_str)
        hora_inicio = dt_time.fromisoformat(hora_inicio_str)
        hora_fim = dt_time.fromisoformat(hora_fim_str)
    except ValueError:
        messages.error(request, "Formato de data ou horário inválido.")
        return redirect("reservas:index")

    if hora_fim <= hora_inicio:
        messages.error(request, "O horário de término deve ser posterior ao horário de início.")
        return redirect("reservas:index")

    if Reserva.existe_conflito(recurso, data_reserva, hora_inicio, hora_fim):
        reservas_conflitantes_total.inc()
        logger.warning(
            "Tentativa de reserva conflitante bloqueada: recurso='%s' responsavel='%s' data=%s horario=%s-%s",
            recurso.nome,
            responsavel,
            data_reserva.isoformat(),
            hora_inicio.strftime("%H:%M"),
            hora_fim.strftime("%H:%M"),
        )
        messages.error(
            request,
            f"Conflito de horário! Já existe uma reserva ativa para '{recurso.nome}' "
            f"em {data_reserva:%d/%m/%Y} nesse intervalo.",
        )
        return redirect("reservas:index")

    reserva = Reserva.objects.create(
        recurso=recurso,
        responsavel=responsavel,
        data=data_reserva,
        hora_inicio=hora_inicio,
        hora_fim=hora_fim,
        observacao=observacao,
    )
    reservas_criadas_total.inc()
    _atualizar_gauge_ativas()

    logger.info(
        "Reserva criada: id=%s recurso='%s' responsavel='%s' data=%s horario=%s-%s",
        reserva.id,
        recurso.nome,
        reserva.responsavel,
        reserva.data.isoformat(),
        reserva.hora_inicio.strftime("%H:%M"),
        reserva.hora_fim.strftime("%H:%M"),
    )
    messages.success(
        request,
        f"Reserva criada para '{recurso.nome}' em {reserva.data:%d/%m/%Y} "
        f"({reserva.hora_inicio:%H:%M} às {reserva.hora_fim:%H:%M}).",
    )
    return redirect("reservas:index")


@require_POST
def cancelar_reserva(request, reserva_id):
    """Cancela uma reserva ativa."""
    reserva = get_object_or_404(Reserva, pk=reserva_id)
    if reserva.status != Reserva.STATUS_ATIVA:
        messages.warning(request, "Apenas reservas ativas podem ser canceladas.")
        return redirect("reservas:index")

    reserva.status = Reserva.STATUS_CANCELADA
    reserva.save(update_fields=["status", "atualizado_em"])

    reservas_canceladas_total.inc()
    _atualizar_gauge_ativas()

    logger.info(
        "Reserva cancelada: id=%s recurso='%s' responsavel='%s' data=%s",
        reserva.id,
        reserva.recurso.nome,
        reserva.responsavel,
        reserva.data.isoformat(),
    )
    messages.info(request, f"Reserva #{reserva.id} cancelada com sucesso.")
    return redirect("reservas:index")


@require_POST
def finalizar_reserva(request, reserva_id):
    """Finaliza/conclui uma reserva ativa."""
    reserva = get_object_or_404(Reserva, pk=reserva_id)
    if reserva.status != Reserva.STATUS_ATIVA:
        messages.warning(request, "Apenas reservas ativas podem ser finalizadas.")
        return redirect("reservas:index")

    reserva.status = Reserva.STATUS_FINALIZADA
    reserva.save(update_fields=["status", "atualizado_em"])

    reservas_concluidas_total.inc()
    _atualizar_gauge_ativas()

    logger.info(
        "Reserva finalizada: id=%s recurso='%s' responsavel='%s' data=%s",
        reserva.id,
        reserva.recurso.nome,
        reserva.responsavel,
        reserva.data.isoformat(),
    )
    messages.success(request, f"Reserva #{reserva.id} finalizada com sucesso.")
    return redirect("reservas:index")


@require_http_methods(["GET", "POST"])
def simular_erro(request):
    """Cenário obrigatório de erro: provoca falha intencional, loga e incrementa métrica."""
    try:
        raise RuntimeError("Falha simulada intencionalmente na rota /simular-erro/")
    except RuntimeError as exc:
        aplicacao_erros_total.inc()
        logger.exception("Erro na aplicação (cenário simulado): %s", exc)
        return render(
            request,
            "reservas/error.html",
            {
                "erro_titulo": "Erro Interno Simulado (HTTP 500)",
                "erro_detalhe": str(exc),
            },
            status=500,
        )


@require_http_methods(["GET", "POST"])
def simular_lentidao(request):
    """Cenário obrigatório de lentidão: aguarda ~3s antes de responder."""
    atraso_segundos = 3.0
    logger.warning(
        "Operação lenta iniciada propositalmente (atraso previsto: %.1fs)",
        atraso_segundos,
    )
    inicio = time.monotonic()
    time.sleep(atraso_segundos)
    duracao = time.monotonic() - inicio
    logger.info("Operação lenta concluída em %.2fs", duracao)

    messages.warning(
        request,
        f"Operação lenta concluída em {duracao:.2f} segundos (simulação de latência).",
    )
    recursos = Recurso.objects.filter(ativo=True)
    reservas = Reserva.objects.select_related("recurso").all()
    return render(
        request,
        "reservas/index.html",
        {
            "recursos": recursos,
            "todos_recursos": Recurso.objects.all(),
            "reservas": reservas,
            "status_filtro": "",
            "recurso_filtro": "",
            "tipo_choices": Recurso.TIPO_CHOICES,
            "status_choices": Reserva.STATUS_CHOICES,
            "latencia_simulada": f"{duracao:.2f}s",
        },
    )


def health(request):
    """Endpoint de verificação de saúde da aplicação e banco de dados."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return JsonResponse(
            {
                "status": "ok",
                "observability_reference": settings.OBSERVABILITY_REFERENCE,
            }
        )
    except Exception as exc:
        aplicacao_erros_total.inc()
        logger.exception("Falha no healthcheck do banco de dados: %s", exc)
        return JsonResponse({"status": "error", "detail": str(exc)}, status=500)
