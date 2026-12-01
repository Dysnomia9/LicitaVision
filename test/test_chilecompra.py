import pytest
import httpx

from integrations.chilecompra import ChileCompraClient

def test_client_initialization(client):
    assert client.ticket == "test-ticket"

    assert client.base_url == (
        "https://api.mercadopublico.cl/servicios/v1/publico"
    )

def test_missing_ticket(api_config, monkeypatch):

    monkeypatch.delenv(
        "CHILECOMPRA_TICKET",
        raising=False
    )

    with pytest.raises(ValueError):
        ChileCompraClient()


def test_get_active_tenders(client, mocker):


    fake_data = {
        "Cantidad": 1,
        "Listado": [
            {
                "CodigoExterno": "1234-56-LP26",
                "Nombre": "Adquisición de computadores"
            }
        ]
    }

    mock_response = mocker.Mock()
    mock_response.json.return_value = fake_data

    mock_get = mocker.patch(
        "integrations.chilecompra.httpx.get",
        return_value=mock_response
    )

    result = client.get_active_tenders()

    assert result == fake_data

    mock_get.assert_called_once_with(
        f"{client.base_url}/licitaciones.json",
        params={
            "ticket": "test-ticket",
            "estado": "activas"
        },
        timeout=30
    )
def test_get_tender_by_code(client, mocker):

    code = "1234-56-LP26"

    fake_data = {
        "Cantidad": 1,
        "Listado": [
            {
                "CodigoExterno": code,
                "Nombre": "Adquisición de computadores"
            }
        ]
    }

    mock_response = mocker.Mock()
    mock_response.json.return_value = fake_data

    mock_get = mocker.patch(
        "integrations.chilecompra.httpx.get",
        return_value=mock_response
    )

    result = client.get_tender_by_code(code)

    assert result == fake_data

    mock_get.assert_called_once_with(
        f"{client.base_url}/licitaciones.json",
        params={
            "ticket": "test-ticket",
            "codigo": code
        },
        timeout=30
    )


def test_http_error(client, mocker):

    request = httpx.Request(
        "GET",
        client.base_url
    )

    response = httpx.Response(
        status_code=503,
        request=request
    )

    mocker.patch(
        "integrations.chilecompra.httpx.get",
        return_value=response
    )

    with pytest.raises(RuntimeError, match="503"):
        client.get_active_tenders()

    request = httpx.Request(
        "GET",
        "https://api.mercadopublico.cl"
    )

    response = httpx.Response(
        status_code=503,
        request=request
    )

    mocker.patch(
        "integrations.chilecompra.httpx.get",
        return_value=response
    )

    client = ChileCompraClient()

    with pytest.raises(RuntimeError, match="503"):
        client.get_active_tenders()