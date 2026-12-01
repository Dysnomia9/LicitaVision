"""Pure validation and normalization of Mercado Público detail responses."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo
import os


class MappingError(ValueError):
    pass


@dataclass
class TenderData:
    code: str
    organization: dict
    unit: dict
    status: dict
    values: dict
    items: list


def text(value, field, required=False, max_length=None):
    if value is None:
        value = ''
    if isinstance(value, (dict, list, bool)):
        raise MappingError(f'{field}: valor inválido')
    value = str(value).strip()
    if required and not value:
        raise MappingError(f'{field}: obligatorio')
    if max_length and len(value) > max_length:
        raise MappingError(f'{field}: longitud excedida')
    return value


def number(value, field, places):
    if value is None or value == '':
        return None
    try:
        result = Decimal(str(value))
        if not result.is_finite() or result != result.quantize(Decimal(1).scaleb(-places)) or abs(result) >= Decimal(10) ** (20 - places):
            raise ValueError
        return result
    except (InvalidOperation, ValueError):
        raise MappingError(f'{field}: decimal inválido') from None


def integer(value, field):
    value = text(value, field, True)
    if not value.isdecimal() or int(value) > 2147483647:
        raise MappingError(f'{field}: entero inválido')
    return int(value)


def boolean(value):
    if value is None or value == '':
        return None
    value = str(value).strip().lower()
    if value in ('1', 'true'):
        return True
    if value in ('0', 'false'):
        return False
    raise MappingError('EsRenovable: booleano inválido')


def date(value, field):
    if value is None or value == '':
        return None
    try:
        result = datetime.fromisoformat(value.strip().replace('Z', '+00:00'))
        if result.tzinfo is None:
            result = result.replace(tzinfo=ZoneInfo(os.getenv('CHILECOMPRA_SOURCE_TIME_ZONE', 'America/Santiago')))
        return result
    except (ValueError, AttributeError, TypeError):
        raise MappingError(f'{field}: fecha inválida') from None


def response_list(response):
    if not isinstance(response, dict) or not isinstance(response.get('Listado'), list):
        raise MappingError('Respuesta de API inválida o con error')
    if any(not isinstance(x, dict) for x in response['Listado']):
        raise MappingError('Listado inválido')
    return response['Listado']


def map_tender(response, requested_code):
    listing = response_list(response)
    if len(listing) != 1:
        raise MappingError('La respuesta debe contener exactamente una licitación')
    source = listing[0]
    code = text(source.get('CodigoExterno'), 'CodigoExterno', True, 100)
    if code != requested_code:
        raise MappingError('El código recibido no coincide con el solicitado')
    buyer = source.get('Comprador')
    if not isinstance(buyer, dict):
        raise MappingError('Comprador: obligatorio')
    org = {'external_code': text(buyer.get('CodigoOrganismo'), 'CodigoOrganismo', True, 100), 'name': text(buyer.get('NombreOrganismo'), 'NombreOrganismo', True, 500)}
    unit = {'external_code': text(buyer.get('CodigoUnidad'), 'CodigoUnidad', True, 100), 'name': text(buyer.get('NombreUnidad'), 'NombreUnidad', True, 500)}
    for key, dest, length in [('RegionUnidad', 'region', 200), ('RutUnidad', 'rut', 20), ('DireccionUnidad', 'address', 500), ('ComunaUnidad', 'commune', 200)]:
        if key in buyer:
            unit[dest] = text(buyer[key], key, max_length=length)
    status = {'code': integer(source.get('CodigoEstado'), 'CodigoEstado'), 'name': text(source.get('Estado'), 'Estado', True, 200)}
    values = {'name': text(source.get('Nombre'), 'Nombre', True, 500)}
    for key, dest, length in [('Descripcion', 'description', None), ('Tipo', 'tender_type', 200), ('Moneda', 'currency', 50), ('FuenteFinanciamiento', 'funding_source', None)]:
        if key in source:
            values[dest] = text(source[key], key, max_length=length)
    if 'MontoEstimado' in source:
        values['estimated_amount'] = number(source['MontoEstimado'], 'MontoEstimado', 2)
    if 'EsRenovable' in source:
        values['is_renewable'] = boolean(source['EsRenovable'])
    dates = source.get('Fechas')
    if dates is not None and not isinstance(dates, dict):
        raise MappingError('Fechas: estructura inválida')
    dates = dates or {}
    for key, dest in [('FechaPublicacion', 'publication_date'), ('FechaAdjudicacion', 'award_date'), ('FechaEstimadaAdjudicacion', 'estimated_award_date')]:
        if key in dates:
            values[dest] = date(dates[key], key)
    if dates.get('FechaCierre') not in (None, ''):
        values['closing_date'] = date(dates['FechaCierre'], 'FechaCierre')
    elif 'FechaCierre' in source:
        values['closing_date'] = date(source['FechaCierre'], 'FechaCierre')
    elif 'FechaCierre' in dates:
        values['closing_date'] = None
    # Explicitly allowed non-personal fields only; no free text or buyer contact data.
    values['raw_data'] = {k: source[k] for k in ('CodigoExterno', 'CodigoEstado', 'Tipo', 'Moneda') if k in source and isinstance(source[k], (str, int))}
    items = []
    if source.get('Items') is not None:
        container = source['Items']
        if not isinstance(container, dict) or not isinstance(container.get('Listado'), list):
            raise MappingError('Items: estructura inválida')
        seen = set()
        for item in container['Listado']:
            if not isinstance(item, dict):
                raise MappingError('Ítem inválido')
            seq = integer(item.get('Correlativo'), 'Correlativo')
            if seq in seen:
                raise MappingError('Correlativo duplicado')
            seen.add(seq)
            category = {'external_code': text(item.get('CodigoCategoria'), 'CodigoCategoria', True, 100), 'name': text(item.get('Categoria'), 'Categoria', True)}
            product = {'external_code': text(item.get('CodigoProducto'), 'CodigoProducto', True, 100), 'name': text(item.get('NombreProducto'), 'NombreProducto', True, 500)}
            fields = {}
            for key, dest, length in [('Descripcion', 'description', None), ('UnidadMedida', 'unit_of_measure', 100)]:
                if key in item:
                    fields[dest] = text(item[key], key, max_length=length)
            if 'Cantidad' in item:
                fields['quantity'] = number(item['Cantidad'], 'Cantidad', 4)
            items.append((seq, category, product, fields))
    return TenderData(code, org, unit, status, values, items)
