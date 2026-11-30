from integrations.chilecompra import ChileCompraClient

def main():
    client = ChileCompraClient()

    print("Conectando con Mercado Público...")

    data = client.get_active_tenders()
    print(f"Licitaciones Encontradas: {data['Cantidad']}")

    for tender in data['Listado'][:10]:
        print(
            f"ID: {tender['CodigoExterno']}",
            f"Nombre: {tender['Nombre']}"
            )

if __name__ == "__main__":
    main()