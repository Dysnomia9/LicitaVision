# Modelo de datos

```mermaid
erDiagram
    REGION ||--o{ PURCHASING_UNIT : contiene
    ORGANIZATION ||--o{ PURCHASING_UNIT : tiene
    PURCHASING_UNIT ||--o{ TENDER : publica
    TENDER_STATUS ||--o{ TENDER : clasifica
    CATEGORY ||--o{ PRODUCT : agrupa
    PRODUCT ||--o{ TENDER_ITEM : identifica
    TENDER ||--o{ TENDER_ITEM : contiene
```

Cada entidad tiene `id` BigAutoField como clave primaria. La regi?n de una unidad puede ser desconocida: la relaci?n es 0..1 para la unidad y 0..N para la regi?n. Las dem?s claves for?neas son obligatorias. Las referencias usan PROTECT; eliminar una licitaci?n elimina sus ?tems con CASCADE. Eliminar una referencia utilizada est? protegido por el ORM de Django.

## Diccionario y correspondencia con la API

| Entidad | Campos y origen |
| --- | --- |
| Region | `name` ?nico: `RegionUnidad`. |
| Organization | `external_code` ?nico: `CodigoOrganismo`; `name`: `NombreOrganismo`. |
| PurchasingUnit | `external_code`: `CodigoUnidad`; `organization` FK: `CodigoOrganismo`; `region` FK opcional: `RegionUnidad`; `name`: `NombreUnidad`; `rut`: `RutUnidad`; `address`: `DireccionUnidad`; `commune`: `ComunaUnidad`. |
| TenderStatus | `code` num?rico ?nico: `CodigoEstado`; `name`: `Estado`. |
| Tender | `external_code` ?nico: `CodigoExterno`; `name`: `Nombre`; `description`: `Descripcion`; `purchasing_unit` FK: `Comprador`; `status` FK: `CodigoEstado`; `tender_type`: `Tipo`; `currency`: `Moneda`; `estimated_amount`: `MontoEstimado`; `publication_date`, `closing_date`, `award_date`, `estimated_award_date`: fechas de `Fechas`; `funding_source`: `FuenteFinanciamiento`; `is_renewable`: `EsRenovable`; `raw_data`: fragmento opcional de origen; `created_at`, `updated_at`: auditor?a local. |
| Category | `external_code` ?nico: `CodigoCategoria`; `name`: `Categoria`, texto completo. |
| Product | `external_code` ?nico: `CodigoProducto`; `category` FK: `CodigoCategoria`; `name`: `NombreProducto`. |
| TenderItem | `tender` FK; `product` FK: `CodigoProducto`; `sequence`: `Correlativo`; `description`: `Descripcion`; `quantity`: `Cantidad`; `unit_of_measure`: `UnidadMedida`. |

Los textos secundarios admiten vac?o; fechas, monto, cantidad, indicador de renovaci?n, regi?n y JSON admiten NULL. El indicador NULL significa desconocido, no falso. Importes usan decimal (20,2) y cantidades (20,4); los timestamps se gestionan con zonas horarias de Django. Los ?ndices de claves for?neas cubren estado y regi?n; existen ?ndices adicionales para fecha de cierre y tipo. Los c?digos externos son cadenas para conservar su formato. La combinaci?n (`tender`, `sequence`) es ?nica.

## Decisiones y validaciones pendientes

- El c?digo de unidad es ?nico por organismo, no globalmente: falta evidencia de unicidad global. Si se verifica, podr? reforzarse la restricci?n tras revisar datos existentes.
- Los identificadores y relaciones esenciales son obligatorios. Una futura sincronizaci?n deber? posponer o resolver registros incompletos, sin inventar referencias.
- El origen puede omitir `FechaCierre` en la ra?z. Una futura importaci?n debe preferir `Fechas.FechaCierre` cuando exista y definir c?mo tratar discrepancias y zonas horarias. Aqu? no se implementa importaci?n.
- Verificar con muestras adicionales formatos, longitudes, precisi?n de importes y cantidades, estabilidad de c?digos, estados, tipos y presencia de referencias. Ajustar el esquema mediante migraciones si se demuestra necesario.
- `raw_data` es opcional y no se rellena autom?ticamente. La futura ingesta debe seleccionar y limpiar expl?citamente los datos, excluyendo credenciales y datos personales de contacto innecesarios; el campo por s? solo no aplica ese filtrado.
