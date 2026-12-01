import os
from urllib.parse import urljoin

import httpx
from dotenv import load_dotenv

load_dotenv()


class ChileCompraClient:
    def __init__(self):
        self.base_url = os.getenv("CHILECOMPRA_BASE_URL").rstrip("/")
        self.ticket = os.getenv("CHILECOMPRA_TICKET")

        if not self.ticket:
            raise ValueError("No se encontró CHILECOMPRA_TICKET en el archivo .env.")



    def _request(self, endpoint: str, params: dict) -> dict:
        url = urljoin(f"{self.base_url}/", endpoint)

        params = {
            "ticket": self.ticket,
            **params
        }

        try:
            response = httpx.get(url, params=params, timeout=30)
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            raise RuntimeError(
                f"La API de Mercado Público respondió {error.response.status_code} al consultar "
                f"{url}. Verifica CHILECOMPRA_BASE_URL y la vigencia del ticket."
            ) from error

        return response.json()


    def get_active_tenders(self) -> dict:
        return self._request("licitaciones.json", {"estado": "activas"})

    def get_tender_by_code(self, code: str) -> dict:
        return self._request("licitaciones.json", 
                             {"codigo": code})
