# Sincronización

El cliente HTTP obtiene el listado y los detalles; el mapper valida y transforma sin acceder al ORM; el servicio persiste y el comando presenta el resultado.

```mermaid
flowchart LR
    API --> Cliente --> Mapper --> Servicio --> PostgreSQL
    Comando --> Servicio
```

El listado de activas se deduplica y limita antes de consultar detalles secuencialmente. Cada detalle se valida antes de iniciar su transacción. Se utilizan las claves únicas del modelo y se guardan solo campos cambiados; los contadores describen licitaciones y también consideran cambios en sus relaciones. Cada transacción es independiente. Una simulación ejecuta la misma validación y persistencia dentro de una transacción que se revierte; sus contadores son hipotéticos.

No se eliminan ítems, incluso si el listado está vacío, porque no se ha confirmado que sea autoritativo. Tampoco se cierran licitaciones ausentes del listado. Los campos opcionales ausentes conservan su valor anterior; un valor nulo explícito lo limpia cuando el modelo lo permite. `raw_data` contiene solo identificadores y campos de clasificación permitidos; no se guardan datos de contacto ni credenciales en ese campo. Los campos de texto funcionales de los modelos se guardan según los datos entregados por la API.

El cliente reintenta hasta tres veces errores de conexión, timeout, 429 y ciertos errores 5xx, con backoff y `Retry-After` limitado a 60 segundos. Autenticación e indisponibilidad persistente detienen el lote; errores individuales se registran sin contenido sensible y permiten continuar. No se registra la URL ni el ticket. El comando devuelve código distinto de cero si existe cualquier fallo, incluidos fallos parciales; las transacciones previas exitosas permanecen guardadas.

Fechas con offset lo conservan; fechas sin offset se interpretan en `CHILECOMPRA_SOURCE_TIME_ZONE`, por defecto `America/Santiago`, supuesto pendiente de validar con Mercado Público. Se prioriza la fecha de cierre anidada y se distingue adjudicación estimada de real. El reloj de creación de la respuesta no es la fecha de creación de la licitación.

```bash
python manage.py sync_tenders --code 1000-27-LP26 --dry-run
python manage.py sync_tenders --active --limit 10 --delay 1
python manage.py sync_tenders --active
```

`--delay` define segundos mínimos entre solicitudes; no presupone un límite oficial. Es necesario verificar formatos reales, semántica de errores en el cuerpo y completitud de los ítems con Mercado Público. El servicio requiere las referencias obligatorias del modelo y rechaza registros incompletos. No se implementan adjudicaciones ni concurrencia.
