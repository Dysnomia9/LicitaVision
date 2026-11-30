import json
from integrations.chilecompra import ChileCompraClient

def main():
    client = ChileCompraClient()

    print("Conectando con Mercado Público...")

    data = client.get_active_tenders()
    
    tenders = data["Listado"]
    if not tenders:
        print("No se encontraron licitaciones activas.")
        return

    code = tenders[0]["CodigoExterno"]
    
    print(f"Obteniendo detalles de la licitación con código: {code}")

    details = client.get_tender_by_code(code)

    print(json.dumps(details, indent=4, ensure_ascii=False))


    

if __name__ == "__main__":
    main()