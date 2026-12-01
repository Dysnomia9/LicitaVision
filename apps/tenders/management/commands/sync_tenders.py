import math
from django.core.management.base import BaseCommand, CommandError
from integrations.chilecompra import ChileCompraClient
from apps.tenders.services.sync import TenderSyncService


class Command(BaseCommand):
    help = 'Sincroniza licitaciones de Mercado Público.'

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--code')
        group.add_argument('--active', action='store_true')
        parser.add_argument('--limit', type=int)
        parser.add_argument('--dry-run', action='store_true')
        parser.add_argument('--delay', type=float, default=0)

    def handle(self, *args, **options):
        if options['limit'] is not None and (not options['active'] or options['limit'] <= 0):
            raise CommandError('--limit requiere --active y un entero positivo')
        if not math.isfinite(options['delay']) or options['delay'] < 0:
            raise CommandError('--delay debe ser un número finito no negativo')
        if options['code'] is not None and not options['code'].strip():
            raise CommandError('--code no puede estar vacío')
        try:
            service = TenderSyncService(ChileCompraClient(delay=options['delay']), dry_run=options['dry_run'])
            result = service.sync_active_tenders(options['limit']) if options['active'] else service.sync_tender(options['code'].strip())
        except ValueError as exc:
            raise CommandError(str(exc)) from None
        if result.dry_run:
            self.stdout.write(self.style.WARNING('SIMULACIÓN: no se guardaron cambios'))
        self.stdout.write(f'Recibidas: {result.received}; procesadas: {result.processed}; creadas: {result.created}; actualizadas: {result.updated}; sin cambios: {result.unchanged}; fallidas: {result.failed}; duración: {result.duration:.2f}s')
        for error in result.errors:
            self.stderr.write(self.style.ERROR(error))
        if result.failed:
            raise CommandError('La sincronización terminó con errores.')
