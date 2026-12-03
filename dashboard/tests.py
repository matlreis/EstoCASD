from datetime import datetime, time, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from estoque.helpers_tests import HOJE, FIXAR_HOJE, AT, DS, DE, criar_emprestimo, criar_admin
from estoque.models import Emprestimo, ItemCASD, ItemZeladoria, LogEmprestimo, Morador, Venda
from .services import DashboardEmprestimoService, DashboardZeladoriaService


EVENTO = LogEmprestimo.Evento
PRAZO = HOJE - timedelta(days=3)  # segunda-feira: prazo já vencido em HOJE
DIA_SEGUINTE = PRAZO + timedelta(days=1)
VESPERA = PRAZO - timedelta(days=1)


def horario_local(dia, hora, minuto=0):
    # data e hora no fuso do projeto (America/Sao_Paulo)
    return timezone.make_aware(datetime.combine(dia, time(hora, minuto)))


def registrar_log(emprestimo, evento, quando):
    # event_date é auto_now_add: para simular o evento em outro momento, o valor é ajustado com update()
    log = LogEmprestimo.objects.create(id_emprestimo=emprestimo, event_type=evento)
    LogEmprestimo.objects.filter(pk=log.pk).update(event_date=quando)
    return log


def criar_morador(email='pedro@test.com'):
    return Morador.objects.create(nome='Pedro/Sonic', ap_vaga='101J Vaga A', email=email, telefone='12999999999')


def emprestar_iniciativa(item, iniciativa='AAAITA', representante='Ana', status=AT, limit_date=PRAZO):
    return Emprestimo.objects.create(id_item=item, iniciativa=iniciativa, representante=representante,
                                     status=status, start_date=limit_date, limit_date=limit_date)


def criar_item_zeladoria(nome='Água 500ml', preco_unitario=Decimal('2.50')):
    return ItemZeladoria.objects.create(nome=nome, quant_total=100, preco_unitario=preco_unitario)


def vender(item, admin, quant=1):
    # cria direto no banco, sem passar pelo service: não altera o estoque nem gera log
    return Venda.objects.create(id_item=item, id_admin=admin, nome_comprador='Pedro', ap_vaga='101D Vaga A',
                                quant=quant, preco_unitario=item.preco_unitario)


@FIXAR_HOJE
class FiltroAtrasosTestCase(TestCase):
    """A regra de atraso, vista pelo ranking de itens (as iniciativas usam o mesmo filtro)."""

    def setUp(self):
        self.item = ItemCASD.objects.create(nome='Caixa de som', quant_total=10)
        self.morador = criar_morador()

    def emprestar(self, status=AT, limit_date=PRAZO):
        return criar_emprestimo(self.item, self.morador, status, limit_date=limit_date, start_date=limit_date)

    def devolver(self, quando):
        emprestimo = self.emprestar(DE)
        registrar_log(emprestimo, EVENTO.DEVOLUCAO_CONFIRMADA, quando)
        return emprestimo

    def sinalizar(self, quando, status=DS):
        emprestimo = self.emprestar(status)
        registrar_log(emprestimo, EVENTO.DEVOLUCAO_SINALIZADA, quando)
        return emprestimo

    def atrasos(self):
        return sum(linha['total_atrasos'] for linha in DashboardEmprestimoService.listar_devolvidos_atrasos())

    # ativos
    def test_ativo_vencido_ontem_conta(self):
        self.emprestar(limit_date=HOJE - timedelta(days=1))
        self.assertEqual(self.atrasos(), 1)

    def test_ativo_que_vence_hoje_nao_conta(self):
        self.emprestar(limit_date=HOJE)
        self.assertEqual(self.atrasos(), 0)

    def test_ativo_que_vence_amanha_nao_conta(self):
        self.emprestar(limit_date=HOJE + timedelta(days=1))
        self.assertEqual(self.atrasos(), 0)

    def test_ativo_agendado_nao_conta(self):
        criar_emprestimo(self.item, self.morador, start_date=HOJE + timedelta(days=1),
                         limit_date=HOJE + timedelta(days=4))
        self.assertEqual(self.atrasos(), 0)

    # devolvidos sem sinalização
    def test_devolvido_no_dia_seguinte_ao_prazo_conta(self):
        self.devolver(horario_local(DIA_SEGUINTE, 10))
        self.assertEqual(self.atrasos(), 1)

    def test_devolvido_antes_do_prazo_nao_conta(self):
        self.devolver(horario_local(VESPERA, 10))
        self.assertEqual(self.atrasos(), 0)

    def test_devolvido_no_dia_do_prazo_nao_conta(self):
        self.devolver(horario_local(PRAZO, 10))
        self.assertEqual(self.atrasos(), 0)

    def test_devolvido_as_23h30_do_dia_do_prazo_nao_conta(self):
        # 23h30 em São Paulo já é o dia seguinte em UTC: a comparação tem que usar a data local
        self.devolver(horario_local(PRAZO, 23, 30))
        self.assertEqual(self.atrasos(), 0)

    def test_devolvido_a_meia_noite_do_dia_seguinte_conta(self):
        self.devolver(horario_local(DIA_SEGUINTE, 0))
        self.assertEqual(self.atrasos(), 1)

    def test_devolvido_as_21h30_da_vespera_nao_conta(self):
        # 21h30 da véspera em São Paulo já é o dia do prazo em UTC
        self.devolver(horario_local(VESPERA, 21, 30))
        self.assertEqual(self.atrasos(), 0)

    # sinalizados
    def test_sinalizado_depois_do_prazo_conta(self):
        self.sinalizar(horario_local(DIA_SEGUINTE, 10))
        self.assertEqual(self.atrasos(), 1)

    def test_sinalizado_no_dia_do_prazo_nao_conta(self):
        self.sinalizar(horario_local(PRAZO, 10))
        self.assertEqual(self.atrasos(), 0)

    def test_sinalizado_as_23h30_do_dia_do_prazo_nao_conta(self):
        self.sinalizar(horario_local(PRAZO, 23, 30))
        self.assertEqual(self.atrasos(), 0)

    def test_sinalizado_no_prazo_e_pendente_com_prazo_vencido_nao_conta(self):
        # PRAZO já passou em HOJE, mas a devolução foi sinalizada a tempo e aguarda o admin
        self.sinalizar(horario_local(VESPERA, 10))
        self.assertEqual(self.atrasos(), 0)

    def test_sinalizado_no_prazo_e_confirmado_depois_nao_conta(self):
        emprestimo = self.sinalizar(horario_local(PRAZO, 10), status=DE)
        registrar_log(emprestimo, EVENTO.DEVOLUCAO_CONFIRMADA, horario_local(HOJE, 10))
        self.assertEqual(self.atrasos(), 0)

    def test_sinalizado_e_confirmado_depois_do_prazo_conta_uma_vez(self):
        emprestimo = self.sinalizar(horario_local(DIA_SEGUINTE, 10), status=DE)
        registrar_log(emprestimo, EVENTO.DEVOLUCAO_CONFIRMADA, horario_local(HOJE, 10))
        self.assertEqual(self.atrasos(), 1)

    # outros
    def test_ativo_vencido_com_varios_logs_conta_uma_vez(self):
        emprestimo = self.emprestar()
        registrar_log(emprestimo, EVENTO.CRIADO, horario_local(VESPERA, 10))
        registrar_log(emprestimo, EVENTO.CRIADO, horario_local(VESPERA, 11))
        self.assertEqual(self.atrasos(), 1)

    def test_log_criado_depois_do_prazo_nao_conta(self):
        emprestimo = self.emprestar(DE)
        registrar_log(emprestimo, EVENTO.CRIADO, horario_local(DIA_SEGUINTE, 10))
        self.assertEqual(self.atrasos(), 0)

    def test_devolvido_sem_logs_nao_conta(self):
        self.emprestar(DE)
        self.assertEqual(self.atrasos(), 0)

    def test_log_atrasado_de_outro_emprestimo_nao_afeta_este(self):
        self.devolver(horario_local(DIA_SEGUINTE, 10))
        self.devolver(horario_local(PRAZO, 10))
        self.assertEqual(self.atrasos(), 1)


@FIXAR_HOJE
class ItensQueAtrasamTestCase(TestCase):
    def setUp(self):
        self.item = ItemCASD.objects.create(nome='Caixa de som', quant_total=10)
        self.morador = criar_morador()

    def atrasar(self, item=None, quant=1):
        return criar_emprestimo(item or self.item, self.morador, quant=quant, start_date=PRAZO, limit_date=PRAZO)

    def ranking(self):
        return [(linha['id_item__nome'], linha['total_atrasos'])
                for linha in DashboardEmprestimoService.listar_devolvidos_atrasos()]

    def test_sem_emprestimos_retorna_vazio(self):
        self.assertEqual(self.ranking(), [])

    def test_item_sem_atraso_nao_aparece(self):
        criar_emprestimo(self.item, self.morador, limit_date=HOJE)
        self.assertEqual(self.ranking(), [])

    def test_soma_os_atrasos_do_item(self):
        self.atrasar()
        self.atrasar()
        self.assertEqual(self.ranking(), [('Caixa de som', 2)])

    def test_quantidade_maior_que_um_conta_como_um_atraso(self):
        self.atrasar(quant=5)
        self.assertEqual(self.ranking(), [('Caixa de som', 1)])

    def test_mais_atrasos_vem_primeiro(self):
        escada = ItemCASD.objects.create(nome='Escada')
        self.atrasar()
        self.atrasar(escada)
        self.atrasar(escada)
        self.assertEqual(self.ranking(), [('Escada', 2), ('Caixa de som', 1)])

    def test_itens_homonimos_ficam_separados(self):
        self.atrasar()
        self.atrasar(ItemCASD.objects.create(nome='Caixa de som'))
        self.assertEqual(self.ranking(), [('Caixa de som', 1), ('Caixa de som', 1)])

    def test_item_removido_continua_no_ranking(self):
        self.atrasar()
        ItemCASD.objects.filter(pk=self.item.pk).update(is_active=False)
        self.assertEqual(self.ranking(), [('Caixa de som', 1)])

    def test_morador_e_iniciativa_somam_no_mesmo_item(self):
        self.atrasar()
        emprestar_iniciativa(self.item)
        self.assertEqual(self.ranking(), [('Caixa de som', 2)])

    def test_resultado_traz_o_id_do_item(self):
        self.atrasar()
        self.assertEqual(DashboardEmprestimoService.listar_devolvidos_atrasos()[0]['id_item'], self.item.pk)


@FIXAR_HOJE
class IniciativasQueAtrasamTestCase(TestCase):
    def setUp(self):
        self.item = ItemCASD.objects.create(nome='Caixa de som', quant_total=10)

    def ranking(self):
        return [(linha['iniciativa'], linha['total_atrasos'])
                for linha in DashboardEmprestimoService.listar_iniciativas_que_atrasam()]

    def test_sem_emprestimos_retorna_vazio(self):
        self.assertEqual(self.ranking(), [])

    def test_emprestimo_de_morador_nao_aparece(self):
        criar_emprestimo(self.item, criar_morador(), start_date=PRAZO, limit_date=PRAZO)
        self.assertEqual(self.ranking(), [])

    def test_iniciativa_sem_atraso_nao_aparece(self):
        emprestar_iniciativa(self.item, limit_date=HOJE)
        self.assertEqual(self.ranking(), [])

    def test_soma_os_atrasos_em_itens_diferentes(self):
        emprestar_iniciativa(self.item)
        emprestar_iniciativa(ItemCASD.objects.create(nome='Escada'))
        self.assertEqual(self.ranking(), [('AAAITA', 2)])

    def test_soma_os_atrasos_com_representantes_diferentes(self):
        emprestar_iniciativa(self.item, representante='Ana')
        emprestar_iniciativa(self.item, representante='Bruno')
        self.assertEqual(self.ranking(), [('AAAITA', 2)])

    def test_iniciativas_distintas_ficam_separadas(self):
        emprestar_iniciativa(self.item, iniciativa='AAAITA')
        emprestar_iniciativa(self.item, iniciativa='ITA Bits')
        self.assertEqual(sorted(self.ranking()), [('AAAITA', 1), ('ITA Bits', 1)])

    def test_mais_atrasos_vem_primeiro(self):
        emprestar_iniciativa(self.item, iniciativa='AAAITA')
        emprestar_iniciativa(self.item, iniciativa='ITA Bits')
        emprestar_iniciativa(self.item, iniciativa='ITA Bits')
        self.assertEqual(self.ranking(), [('ITA Bits', 2), ('AAAITA', 1)])

    def test_sinalizada_e_confirmada_com_atraso_conta_uma_vez(self):
        emprestimo = emprestar_iniciativa(self.item, status=DE)
        registrar_log(emprestimo, EVENTO.DEVOLUCAO_SINALIZADA, horario_local(DIA_SEGUINTE, 10))
        registrar_log(emprestimo, EVENTO.DEVOLUCAO_CONFIRMADA, horario_local(HOJE, 10))
        self.assertEqual(self.ranking(), [('AAAITA', 1)])

    def test_devolvida_com_atraso_conta(self):
        emprestimo = emprestar_iniciativa(self.item, status=DE)
        registrar_log(emprestimo, EVENTO.DEVOLUCAO_CONFIRMADA, horario_local(DIA_SEGUINTE, 10))
        self.assertEqual(self.ranking(), [('AAAITA', 1)])

    def test_devolvida_no_prazo_nao_conta(self):
        emprestimo = emprestar_iniciativa(self.item, status=DE)
        registrar_log(emprestimo, EVENTO.DEVOLUCAO_CONFIRMADA, horario_local(PRAZO, 10))
        self.assertEqual(self.ranking(), [])


class VendasTestCase(TestCase):
    def setUp(self):
        self.admin = criar_admin()
        self.item = criar_item_zeladoria()

    def ranking(self):
        return [(linha['id_item__nome'], linha['total_vendido']) for linha in DashboardZeladoriaService.listar_vendas()]

    def test_sem_vendas_retorna_vazio(self):
        self.assertEqual(self.ranking(), [])

    def test_item_sem_vendas_nao_aparece(self):
        vender(self.item, self.admin)
        criar_item_zeladoria(nome='Balde')
        self.assertEqual(self.ranking(), [('Água 500ml', 1)])

    def test_soma_as_quantidades_e_nao_o_numero_de_vendas(self):
        vender(self.item, self.admin, quant=2)
        vender(self.item, self.admin, quant=3)
        self.assertEqual(self.ranking(), [('Água 500ml', 5)])

    def test_mais_vendido_vem_primeiro(self):
        balde = criar_item_zeladoria(nome='Balde')
        vender(self.item, self.admin, quant=1)
        vender(balde, self.admin, quant=2)
        self.assertEqual(self.ranking(), [('Balde', 2), ('Água 500ml', 1)])

    def test_muitas_vendas_pequenas_nao_superam_uma_grande(self):
        balde = criar_item_zeladoria(nome='Balde')
        for _ in range(3):
            vender(self.item, self.admin, quant=1)
        vender(balde, self.admin, quant=5)
        self.assertEqual(self.ranking(), [('Balde', 5), ('Água 500ml', 3)])

    def test_itens_homonimos_ficam_separados(self):
        vender(self.item, self.admin)
        vender(criar_item_zeladoria(), self.admin)
        self.assertEqual(self.ranking(), [('Água 500ml', 1), ('Água 500ml', 1)])

    def test_item_removido_continua_no_ranking(self):
        vender(self.item, self.admin, quant=2)
        ItemZeladoria.objects.filter(pk=self.item.pk).update(is_active=False)
        self.assertEqual(self.ranking(), [('Água 500ml', 2)])

    def test_item_com_preco_zero_conta(self):
        vender(criar_item_zeladoria(preco_unitario=Decimal('0.00')), self.admin, quant=2)
        self.assertEqual(self.ranking(), [('Água 500ml', 2)])

    def test_mudar_o_preco_nao_altera_o_total_vendido(self):
        vender(self.item, self.admin, quant=2)
        ItemZeladoria.objects.filter(pk=self.item.pk).update(preco_unitario=Decimal('9.90'))
        self.assertEqual(self.ranking(), [('Água 500ml', 2)])


@FIXAR_HOJE
class DashboardViewTestCase(TestCase):
    def setUp(self):
        self.admin = criar_admin()
        self.client.force_login(self.admin)
        self.url = reverse('dashboard:dashboard_view')
        self.item = ItemCASD.objects.create(nome='Caixa de som', quant_total=100)
        self.morador = criar_morador()

    def abrir(self):
        return self.client.get(self.url)

    def contexto(self, chave):
        return self.abrir().context[chave]

    def atrasar(self, item=None):
        criar_emprestimo(item or self.item, self.morador, start_date=PRAZO, limit_date=PRAZO)

    def preencher_rankings(self):
        # vendas: Balde 2, Água 1. atrasos: Escada 3, Caixa de som 1. iniciativas: ITA Bits 2, AAAITA 1
        agua, balde = criar_item_zeladoria(), criar_item_zeladoria(nome='Balde')
        vender(agua, self.admin, quant=1)
        vender(balde, self.admin, quant=2)
        escada = ItemCASD.objects.create(nome='Escada', quant_total=100)
        self.atrasar()
        emprestar_iniciativa(escada, iniciativa='ITA Bits')
        emprestar_iniciativa(escada, iniciativa='ITA Bits')
        emprestar_iniciativa(escada, iniciativa='AAAITA')

    # acesso
    def test_anonimo_e_redirecionado_para_o_login(self):
        self.client.logout()
        resposta = self.abrir()
        login = reverse('autenticacao:login')
        self.assertRedirects(resposta, f'{login}?next={self.url}', fetch_redirect_response=False)

    def test_admin_abre_a_pagina(self):
        self.assertEqual(self.abrir().status_code, 200)

    def test_usa_o_template_do_dashboard(self):
        self.assertTemplateUsed(self.abrir(), 'dashboard/dashboard.html')

    # contexto com dados
    def test_contexto_traz_os_itens_vendidos_em_ordem(self):
        self.preencher_rankings()
        self.assertEqual(self.contexto('itens_vendidos'), ['Balde', 'Água 500ml'])

    def test_contexto_traz_os_totais_vendidos_em_ordem(self):
        self.preencher_rankings()
        self.assertEqual(self.contexto('valores_totais'), [2, 1])

    def test_contexto_traz_os_itens_atrasados_em_ordem(self):
        # os empréstimos das iniciativas também contam para o item
        self.preencher_rankings()
        self.assertEqual(self.contexto('itens_atrasados'), ['Escada', 'Caixa de som'])

    def test_contexto_traz_os_totais_de_atraso_em_ordem(self):
        self.preencher_rankings()
        self.assertEqual(self.contexto('atrasos_totais'), [3, 1])

    def test_contexto_traz_as_iniciativas_em_ordem(self):
        self.preencher_rankings()
        self.assertEqual(self.contexto('iniciativas_que_atrasam'), ['ITA Bits', 'AAAITA'])

    def test_contexto_traz_os_atrasos_das_iniciativas_em_ordem(self):
        self.preencher_rankings()
        self.assertEqual(self.contexto('atrasos_das_iniciativas'), [2, 1])

    # contexto sem dados
    def test_sem_vendas_lista_de_itens_vendidos_fica_vazia(self):
        self.assertEqual(self.contexto('itens_vendidos'), [])

    def test_sem_vendas_lista_de_totais_vendidos_fica_vazia(self):
        self.assertEqual(self.contexto('valores_totais'), [])

    def test_sem_atrasos_lista_de_itens_atrasados_fica_vazia(self):
        self.assertEqual(self.contexto('itens_atrasados'), [])

    def test_sem_atrasos_lista_de_totais_de_atraso_fica_vazia(self):
        self.assertEqual(self.contexto('atrasos_totais'), [])

    def test_sem_atrasos_lista_de_iniciativas_fica_vazia(self):
        self.assertEqual(self.contexto('iniciativas_que_atrasam'), [])

    def test_sem_atrasos_lista_de_atrasos_das_iniciativas_fica_vazia(self):
        self.assertEqual(self.contexto('atrasos_das_iniciativas'), [])

    # limite de 10 por ranking: com 11, o de menor total fica de fora
    def test_vendas_mostram_os_10_mais_vendidos(self):
        for i in range(1, 12):
            vender(criar_item_zeladoria(nome=f'Item {i}'), self.admin, quant=i)
        self.assertEqual(self.contexto('itens_vendidos'), [f'Item {i}' for i in range(11, 1, -1)])

    def test_atrasos_mostram_os_10_itens_que_mais_atrasam(self):
        for i in range(1, 12):
            item = ItemCASD.objects.create(nome=f'Item {i}', quant_total=100)
            for _ in range(i):
                self.atrasar(item)
        self.assertEqual(self.contexto('itens_atrasados'), [f'Item {i}' for i in range(11, 1, -1)])

    def test_iniciativas_mostram_as_10_que_mais_atrasam(self):
        for i in range(1, 12):
            for _ in range(i):
                emprestar_iniciativa(self.item, iniciativa=f'Iniciativa {i}')
        self.assertEqual(self.contexto('iniciativas_que_atrasam'), [f'Iniciativa {i}' for i in range(11, 1, -1)])

    # nomes especiais
    def test_nome_com_acento_aspas_e_apostrofo_chega_integro(self):
        emprestar_iniciativa(self.item, iniciativa='Fórmula "ITA" d\'Água')
        self.assertEqual(self.contexto('iniciativas_que_atrasam'), ['Fórmula "ITA" d\'Água'])

    def test_script_no_nome_da_iniciativa_e_escapado(self):
        # a iniciativa vem do formulário público de empréstimo
        emprestar_iniciativa(self.item, iniciativa='</script><script>alert(1)</script>')
        self.assertNotContains(self.abrir(), '</script><script>alert(1)')

    def test_script_no_nome_do_item_do_casd_e_escapado(self):
        self.atrasar(ItemCASD.objects.create(nome='</script><script>alert(1)</script>'))
        self.assertNotContains(self.abrir(), '</script><script>alert(1)')

    def test_script_no_nome_do_item_da_zeladoria_e_escapado(self):
        vender(criar_item_zeladoria(nome='</script><script>alert(1)</script>'), self.admin)
        self.assertNotContains(self.abrir(), '</script><script>alert(1)')

    # página
    def test_tem_o_grafico_de_vendas(self):
        self.assertContains(self.abrir(), '<canvas id="graficoVendas"></canvas>', html=True)

    def test_tem_o_grafico_de_atrasos(self):
        self.assertContains(self.abrir(), '<canvas id="graficoAtrasos"></canvas>', html=True)

    def test_tem_o_grafico_de_iniciativas(self):
        self.assertContains(self.abrir(), '<canvas id="graficoIniciativas"></canvas>', html=True)

    def test_cabecalho_do_admin_tem_link_para_o_dashboard(self):
        resposta = self.client.get(reverse('estoque:item_list'))
        self.assertContains(resposta, f'href="{self.url}"')

    def test_cabecalho_do_anonimo_nao_tem_link_para_o_dashboard(self):
        self.client.logout()
        resposta = self.client.get(reverse('estoque:item_list'))
        self.assertNotContains(resposta, f'href="{self.url}"')
