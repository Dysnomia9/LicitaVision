# API de LicitaVision

API p?blica de lectura, versionada en `/api/v1/`. Consulta ?nicamente PostgreSQL local; la ingesta se ejecuta por separado. Los serializers enumeran expl?citamente los campos y excluyen `raw_data`, credenciales y datos personales. La unidad compradora se identifica en contexto de su organismo; su c?digo no es global.

```mermaid
flowchart LR
  Frontend --> API[DRF /api/v1/]
  API --> DB[(PostgreSQL)]
  ETL[Sincronizaci?n independiente] --> DB
```

| GET | Recurso |
|---|---|
| `/api/v1/` | ?ndice |
| `/api/v1/tenders/`, `/api/v1/tenders/{external_code}/` | Licitaciones |
| `/api/v1/regions/` | Regiones (el `id` es local) |
| `/api/v1/organizations/`, `/api/v1/organizations/{external_code}/` | Organismos |
| `/api/v1/purchasing-units/` | Unidades compradoras |
| `/api/v1/categories/`, `/api/v1/categories/{external_code}/` | Categor?as |
| `/api/v1/products/`, `/api/v1/products/{external_code}/` | Productos |
| `/api/v1/statuses/` | Estados |
| `/api/v1/health/` | Estado de aplicaci?n y base de datos |

El listado de licitaciones ofrece datos b?sicos, estado, organismo, unidad, regi?n y fechas. El detalle incluye descripci?n, financiaci?n, adjudicaci?n, unidad y sus ?tems con productos y categor?as. Los decimales se serializan como cadenas JSON para preservar precisi?n; valores desconocidos se representan como `null`, y fechas como ISO 8601 con zona configurada.

Ejemplo abreviado: `{"count":1,"next":null,"previous":null,"results":[{"external_code":"100-X","name":"Servicio","estimated_amount":"100.25","is_renewable":true}]}`. La respuesta real incluye los dem?s campos documentados en OpenAPI.

## Filtros de licitaciones

Se combinan mediante AND. `region` es el ID local; `region_name` y `commune` buscan subcadenas sin distinguir may?sculas; `organization`, `category` y `product` son c?digos externos exactos; `status` es c?digo num?rico. `tender_type` y `currency` son coincidencias exactas sin distinguir may?sculas. `min_amount` y `max_amount` son inclusivos y requieren `currency`, para evitar comparar monedas distintas. `published_from`, `published_to`, `closing_from` y `closing_to` reciben fechas ISO `YYYY-MM-DD`, inclusivas en la zona horaria de Django. `is_renewable` e `is_open` aceptan `true` o `false`. Los valores nulos no cumplen comparaciones de rango. Rangos invertidos y valores inv?lidos producen 400.

`is_open=true` selecciona ?nicamente estado llamado exactamente ?Publicada? (sin distinguir may?sculas) y cierre futuro; `false` selecciona ese mismo estado con cierre vencido. Estados diferentes y cierres desconocidos quedan sin clasificar en ambos casos: no hay un cat?logo de estados suficientemente validado en el proyecto. La clasificaci?n depende del nombre recibido y requiere verificarla con datos oficiales.

Ejemplo: `/api/v1/tenders/?region_name=Magallanes&is_open=true&currency=CLP&min_amount=1000000`.

Las unidades aceptan `organization__external_code`, `region` y `commune__icontains`; los productos aceptan `category__external_code`. Organismos, unidades, productos y categor?as aceptan `search` por nombre o c?digo.

## B?squeda y orden

`search` busca c?digo, nombre, descripci?n, organismo, unidad, producto y categor?a; separa palabras y requiere que cada t?rmino coincida en alguno de esos campos. Utiliza b?squeda ORM sin motor externo; normalmente distingue acentos seg?n la colaci?n de PostgreSQL y no ofrece relevancia ling??stica. Puede ser costosa con grandes vol?menes.

`ordering` permite `name`, `external_code`, `publication_date`, `closing_date`, `estimated_amount`, `updated_at`; un prefijo `-` invierte la direcci?n. Por defecto se usa `-publication_date`; los nulos van al final en ambas direcciones y la clave local desempata. Ordenar montos de distintas monedas no implica equivalencia econ?mica; filtre por moneda para compararlos. La paginaci?n por n?mero de p?gina puede variar si se insertan o actualizan registros entre solicitudes.

## Paginaci?n y errores

Todos los listados usan `page` y `page_size`, con 20 por defecto y m?ximo 100. Tama?os inv?lidos o no positivos usan el valor predeterminado; los superiores a 100 se limitan a 100. P?gina inexistente devuelve 404. La envoltura incluye `count`, `next`, `previous` y `results`.

DRF devuelve errores como `{"detail":"No encontrado."}` o un objeto de errores por campo, con 400 para validaci?n, 404 para recursos o p?ginas inexistentes, 405 para m?todos no admitidos y 429 para throttling. El l?mite puede incluir `Retry-After`. No se aceptan escrituras.

## Seguridad, documentaci?n y disponibilidad

CORS permite solo `CORS_ALLOWED_ORIGINS` (por defecto los dos or?genes locales de Vite); no se habilitan credenciales CORS. Los l?mites `API_THROTTLE_ANON` y `API_THROTTLE_USER` por defecto son `100/hour` y `1000/hour`. El throttling DRF utiliza la cach? configurada y no sustituye protecci?n de infraestructura contra denegaci?n de servicio; con cach? local los l?mites no se comparten entre procesos. Admin y CSRF conservan su configuraci?n.

OpenAPI: `/api/schema/`; Swagger: `/api/docs/`; ReDoc: `/api/redoc/`. El health check ejecuta `SELECT 1` y devuelve `{"status":"healthy","database":"available"}` o 503 con `{"status":"unhealthy","database":"unavailable"}` sin detalles internos. Es una verificaci?n puntual, no un diagn?stico integral.

El listado utiliza `select_related` para referencias y `Exists` para filtros de ?tems; el detalle a?ade una consulta `prefetch_related` con producto y categor?a. Se conservan los ?ndices existentes sin migraciones. La b?squeda sobre relaciones usa la eliminaci?n de duplicados de DRF. Las b?squedas y conversiones de fecha pueden requerir ?ndices adicionales cuando existan mediciones reales.

```javascript
const url = new URL('/api/v1/tenders/', 'http://localhost:8000');
url.searchParams.set('region_name', 'Magallanes');
const response = await fetch(url);
if (!response.ok) throw new Error(`HTTP ${response.status}`);
const { results, next } = await response.json();
```
