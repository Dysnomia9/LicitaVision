"""HTTP transport with bounded retries and credential-safe errors."""
import os
import time
from datetime import datetime, timezone
from decimal import Decimal
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin

import httpx
from dotenv import load_dotenv

load_dotenv()


class ChileCompraError(RuntimeError):
    def __init__(self, message, *, global_error=False):
        super().__init__(message)
        self.global_error = global_error


class ChileCompraClient:
    def __init__(self, delay=0):
        self.base_url = (os.getenv('CHILECOMPRA_BASE_URL') or '').rstrip('/')
        self.ticket = os.getenv('CHILECOMPRA_TICKET')
        if not self.ticket:
            raise ValueError('No se encontró CHILECOMPRA_TICKET en el archivo .env.')
        if not self.base_url:
            raise ValueError('No se encontró CHILECOMPRA_BASE_URL.')
        self.delay = delay
        self._last_request = None

    def _request(self, endpoint, params):
        url = urljoin(f'{self.base_url}/', endpoint)
        for attempt in range(3):
            if self._last_request is not None:
                time.sleep(max(0, self.delay - (time.monotonic() - self._last_request)))
            try:
                self._last_request = time.monotonic()
                response = httpx.get(url, params={'ticket': self.ticket, **params}, timeout=30)
                response.raise_for_status()
                try:
                    return response.json(parse_float=Decimal)
                except ValueError:
                    raise ChileCompraError('La API devolvió JSON inválido') from None
            except httpx.HTTPStatusError as error:
                status = error.response.status_code
                transient = status == 429 or status in (500, 502, 503, 504)
                if not transient or attempt == 2:
                    raise ChileCompraError(f'La API respondió HTTP {status}', global_error=status in (401, 403, 429, 500, 502, 503, 504)) from None
                retry_after = error.response.headers.get('Retry-After', '')
                try:
                    wait = float(retry_after)
                except ValueError:
                    try:
                        wait = (parsedate_to_datetime(retry_after) - datetime.now(timezone.utc)).total_seconds()
                    except (ValueError, TypeError, OverflowError):
                        wait = 0
                time.sleep(max(2 ** attempt, min(max(wait, 0), 60)))
            except (httpx.TimeoutException, httpx.NetworkError):
                if attempt == 2:
                    raise ChileCompraError('Error de conexión o tiempo de espera de la API', global_error=True) from None
                time.sleep(2 ** attempt)

    def get_active_tenders(self):
        return self._request('licitaciones.json', {'estado': 'activas'})

    def get_tender_by_code(self, code):
        return self._request('licitaciones.json', {'codigo': code})
