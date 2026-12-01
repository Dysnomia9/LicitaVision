import copy
from decimal import Decimal
from unittest.mock import Mock, patch

import pytest
from django.core.management import call_command, CommandError
from apps.tenders.models import Tender, TenderItem
from apps.tenders.services.mapper import MappingError, map_tender, boolean
from apps.tenders.services.sync import TenderSyncService


@pytest.fixture
def detail():
    return {'Listado': [{'CodigoExterno': '001-X', 'Nombre': ' Aseo ', 'CodigoEstado': 5, 'Estado': ' Publicada ', 'Comprador': {'CodigoOrganismo': '001', 'NombreOrganismo': 'Organismo', 'CodigoUnidad': '02', 'NombreUnidad': 'Unidad', 'RegionUnidad': ' Biobío '}, 'MontoEstimado': '12.50', 'EsRenovable': '0', 'FechaCierre': None, 'Fechas': {'FechaCierre': '2026-12-07T15:00:00', 'FechaPublicacion': '2026-11-17T12:00:00+02:00'}, 'Items': {'Listado': [{'Correlativo': 1, 'CodigoProducto': 42, 'CodigoCategoria': '007', 'Categoria': 'Aseo', 'NombreProducto': 'Limpieza', 'Cantidad': '1.25'}]}, 'ticket': 'secret', 'Email': 'personal@example.com'}]}


def test_mapper(detail):
    data = map_tender(detail, '001-X')
    assert data.organization['external_code'] == '001'
    assert data.unit['region'] == 'Biobío'
    assert data.values['estimated_amount'] == Decimal('12.50')
    assert data.values['is_renewable'] is False
    assert data.values['closing_date'].utcoffset().total_seconds() == -3 * 3600
    assert data.values['publication_date'].utcoffset().total_seconds() == 2 * 3600
    assert data.items[0][2]['external_code'] == '42'
    assert 'ticket' not in data.values['raw_data'] and 'Email' not in data.values['raw_data']
    assert boolean('1') is True


@pytest.mark.parametrize('mutate', [lambda x: x.update(Listado=[]), lambda x: x['Listado'][0].pop('Nombre'), lambda x: x['Listado'][0].update(EsRenovable='maybe'), lambda x: x['Listado'][0]['Fechas'].update(FechaCierre='bad'), lambda x: x['Listado'][0].update(MontoEstimado='1.234')])
def test_invalid(detail, mutate):
    mutate(detail)
    with pytest.raises(MappingError):
        map_tender(detail, '001-X')


@pytest.mark.django_db
def test_sync_idempotence_update_and_preserve(detail):
    client = Mock()
    client.get_tender_by_code.return_value = detail
    service = TenderSyncService(client)
    assert service.sync_tender('001-X').created == 1
    before = Tender.objects.get().updated_at
    assert service.sync_tender('001-X').unchanged == 1
    assert Tender.objects.get().updated_at == before
    detail['Listado'][0]['Nombre'] = 'Nuevo'
    detail['Listado'][0].pop('Items')
    assert service.sync_tender('001-X').updated == 1
    assert Tender.objects.get().name == 'Nuevo'
    assert TenderItem.objects.count() == 1


@pytest.mark.django_db
def test_dry_run_and_rollback(detail):
    client = Mock()
    client.get_tender_by_code.return_value = detail
    assert TenderSyncService(client, dry_run=True).sync_tender('001-X').created == 1
    assert Tender.objects.count() == 0
    with patch('apps.tenders.services.sync.TenderItem.save', side_effect=__import__('django').db.IntegrityError('sensitive')):
        assert TenderSyncService(client).sync_tender('001-X').failed == 1
    assert Tender.objects.count() == 0


@pytest.mark.django_db
def test_active_limit_and_independent_errors(detail):
    client = Mock()
    client.get_active_tenders.return_value = {'Listado': [{'CodigoExterno': 'bad'}, {'CodigoExterno': '001-X'}, {'CodigoExterno': '001-X'}, {'CodigoExterno': 'third'}]}
    client.get_tender_by_code.side_effect = [{'Listado': []}, detail]
    result = TenderSyncService(client).sync_active_tenders(limit=2)
    assert (result.received, result.processed, result.failed, result.created) == (4, 1, 1, 1)
    assert client.get_tender_by_code.call_count == 2


def test_command_validation():
    with pytest.raises(CommandError):
        call_command('sync_tenders', active=True, limit=0)
    with pytest.raises(CommandError):
        call_command('sync_tenders', code='x', limit=2)
