"""Transactional persistence and orchestration of tender synchronization."""
from dataclasses import dataclass, field
import logging
import time

from django.core.exceptions import ValidationError
from django.db import DatabaseError, transaction
from apps.catalog.models import Category, Product
from apps.geography.models import Region
from apps.organizations.models import Organization, PurchasingUnit
from apps.tenders.models import Tender, TenderItem, TenderStatus
from integrations.chilecompra import ChileCompraError
from .mapper import MappingError, map_tender, response_list, text

logger = logging.getLogger(__name__)


@dataclass
class SyncResult:
    received: int = 0
    processed: int = 0
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    failed: int = 0
    duration: float = 0
    errors: list = field(default_factory=list)
    dry_run: bool = False


def upsert(model, lookup, values, dry_run=False):
    unsaved = any(hasattr(value, 'pk') and value.pk is None for value in lookup.values())
    obj = None if unsaved else model.objects.filter(**lookup).first()
    if obj is None:
        obj = model(**lookup, **values)
        excluded = [f.name for f in model._meta.fields if f.is_relation and getattr(obj, f.name, None) is not None and getattr(obj, f.name).pk is None]
        obj.full_clean(exclude=excluded, validate_unique=False, validate_constraints=False)
        if not dry_run:
            obj.save()
        return obj, True, True
    changed = [name for name, value in values.items() if getattr(obj, name) != value]
    if changed:
        for name in changed:
            setattr(obj, name, values[name])
        excluded = [f.name for f in model._meta.fields if f.is_relation and getattr(obj, f.name, None) is not None and getattr(obj, f.name).pk is None]
        obj.full_clean(exclude=excluded, validate_unique=False, validate_constraints=False)
        if not dry_run:
            obj.save(update_fields=changed + (['updated_at'] if isinstance(obj, Tender) else []))
    return obj, False, bool(changed)


class TenderSyncService:
    def __init__(self, client, dry_run=False):
        self.client = client
        self.dry_run = dry_run

    def _persist(self, data):
        with transaction.atomic():
            def save(model, lookup, values):
                return upsert(model, lookup, values, self.dry_run)

            org, _, changed = save(Organization, {'external_code': data.organization['external_code']}, {'name': data.organization['name']})
            unit_values = {k: v for k, v in data.unit.items() if k not in ('external_code', 'region')}
            if 'region' in data.unit:
                unit_values['region'] = save(Region, {'name': data.unit['region']}, {})[0] if data.unit['region'] else None
            unit, _, c = save(PurchasingUnit, {'organization': org, 'external_code': data.unit['external_code']}, unit_values)
            changed |= c
            status, _, c = save(TenderStatus, {'code': data.status['code']}, {'name': data.status['name']})
            changed |= c
            tender, created, c = save(Tender, {'external_code': data.code}, {**data.values, 'purchasing_unit': unit, 'status': status})
            changed |= c
            for sequence, category, product, values in data.items:
                cat, _, c = save(Category, {'external_code': category['external_code']}, {'name': category['name']})
                changed |= c
                prod, _, c = save(Product, {'external_code': product['external_code']}, {'name': product['name'], 'category': cat})
                changed |= c
                _, _, c = save(TenderItem, {'tender': tender, 'sequence': sequence}, {**values, 'product': prod})
                changed |= c
            return 'created' if created else 'updated' if changed else 'unchanged'

    def _one(self, code, result):
        try:
            data = map_tender(self.client.get_tender_by_code(code), code)
            outcome = self._persist(data)
            setattr(result, outcome, getattr(result, outcome) + 1)
            result.processed += 1
            logger.info('Licitación procesada: %s (%s)', code, outcome)
        except (MappingError, ChileCompraError, ValidationError, DatabaseError) as exc:
            result.failed += 1
            # Do not log exception text: DB and third-party errors can contain sensitive values.
            message = f'{code}: {type(exc).__name__}'
            result.errors.append(message)
            logger.warning('Error de sincronización: %s', message)
            if isinstance(exc, ChileCompraError) and exc.global_error:
                raise

    def sync_tender(self, code):
        start = time.monotonic()
        result = SyncResult(received=1, dry_run=self.dry_run)
        try:
            self._one(text(code, 'Código', True, 100), result)
        except ChileCompraError:
            pass
        finally:
            result.duration = time.monotonic() - start
        logger.info('Sincronización terminada: %s', result)
        return result

    def sync_active_tenders(self, limit=None):
        if limit is not None and (isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0):
            raise ValueError('El límite debe ser un entero positivo')
        start = time.monotonic()
        result = SyncResult(dry_run=self.dry_run)
        logger.info('Inicio de sincronización de licitaciones activas')
        try:
            listing = response_list(self.client.get_active_tenders())
            result.received = len(listing)
            codes = []
            seen = set()
            for entry in listing:
                try:
                    code = text(entry.get('CodigoExterno'), 'CodigoExterno', True, 100)
                except MappingError:
                    result.failed += 1
                    result.errors.append('Listado: código inválido')
                    continue
                if code not in seen:
                    codes.append(code)
                    seen.add(code)
            for code in codes[:limit]:
                self._one(code, result)
        except (ChileCompraError, MappingError) as exc:
            if not isinstance(exc, ChileCompraError) or not result.failed:
                result.failed += 1
                result.errors.append(f'API: {type(exc).__name__}')
        finally:
            result.duration = time.monotonic() - start
        logger.info('Sincronización terminada: %s', result)
        return result
