import pytest

from integrations.chilecompra import ChileCompraClient


@pytest.fixture
def api_config(monkeypatch):
    monkeypatch.setenv(
        "CHILECOMPRA_TICKET", "test-ticket"
    )

    monkeypatch.setenv(
        "CHILECOMPRA_BASE_URL",
        "https://api.mercadopublico.cl/servicios/v1/publico"
    )


@pytest.fixture
def client(api_config):
    return ChileCompraClient()