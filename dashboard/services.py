from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.db.models import OuterRef, Exists, Sum, Count, F, Q

from estoque.models import (
    Emprestimo,
    Venda,
    LogEmprestimo
)

class DashboardEmprestimoService():

    @staticmethod
    def _filtro_atrasos():
        sinalizacoes = LogEmprestimo.objects.filter(
            id_emprestimo=OuterRef('pk'), event_type='DEVOLUCAO_SINALIZADA'
        )
        devolvidos_atrasados = Q(
                    logemprestimo__event_type='DEVOLUCAO_CONFIRMADA',
                    logemprestimo__event_date__date__gt=F('limit_date')
        ) & ~Exists(sinalizacoes)
        
        solicitados_atrasados = Q(
            logemprestimo__event_type='DEVOLUCAO_SINALIZADA',
            logemprestimo__event_date__date__gt=F('limit_date')
        )

        ativos_atrasados = Q(
            status='ATIVO',
            limit_date__lt=timezone.localdate()
        )

        return devolvidos_atrasados | solicitados_atrasados | ativos_atrasados

    @staticmethod
    def listar_devolvidos_atrasos():
        return (
            Emprestimo.objects
            .filter(DashboardEmprestimoService._filtro_atrasos())
            .values('id_item', 'id_item__nome')
            .annotate(total_atrasos=Count('id', distinct=True))
            .order_by('-total_atrasos')
        )

    @staticmethod
    def listar_iniciativas_que_atrasam():
        return(
            Emprestimo.objects
            .filter(DashboardEmprestimoService._filtro_atrasos())
            .exclude(iniciativa='')
            .values('iniciativa')
            .annotate(total_atrasos=Count('id', distinct=True))
            .order_by('-total_atrasos')
        )


class DashboardZeladoriaService:

    @staticmethod
    def listar_vendas():
        return (
            Venda.objects
            .values('id_item', 'id_item__nome')
            .annotate(total_vendido=Sum('quant'))
            .order_by('-total_vendido')
        )