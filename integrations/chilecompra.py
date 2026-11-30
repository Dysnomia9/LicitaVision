import os

import httpx
from dotenv import load_dotenv

load_dotenv()

class ChileCompraClient:
    def __init__(self):
        self.base_url = os.getenv("CHILECOMPRA_BASE_URL")
        self.ticket = os.getenv("CHILECOMPRA_TICKET")
        if not self.base_url or not self.ticket:
            raise ValueError("Credenciales Incorrectas o no se encontraron.")

    def get_active_tenders(self) -> dict:
        url = f"{self.base_url.rstrip('/')}/servicios/v1/publico/licitaciones.json"
        params = {
            "ticket": self.ticket,
            "estado": "activas"
        }   

        response = httpx.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        return response.json()
