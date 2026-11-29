from django.core.management.base import BaseCommand, CommandError
from notificacao.services import NotificacaoService


class Command(BaseCommand):
    help = 'Notifica empréstimos atrasados por e-mail.'

    def handle(self, *args, **options):
        emprestimos = list(NotificacaoService.emprestimos_a_notificar())

        if not emprestimos:
            self.stdout.write('Nenhum atraso a notificar.')
            return

        alertas_enviados = 0
        for e in emprestimos:
            try:
                NotificacaoService.enviar_alerta_atraso(e)
            except OSError as err:
                self.stderr.write(
                    f'Não foi possível enviar o alerta do empréstimo #{e.pk} ({e.id_item.nome}). '
                    f'Erro: {type(err).__name__}'
                )
            else:
                self.stdout.write(f'Alerta enviado para o empréstimo #{e.pk} ({e.id_item.nome}).')
                alertas_enviados += 1

        self.stdout.write(f'Alertas enviados: {alertas_enviados} de {len(emprestimos)}.')
        falhas = len(emprestimos) - alertas_enviados
        if falhas:
            raise CommandError(f'{falhas} alerta(s) não enviado(s).')
