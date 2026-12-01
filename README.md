
# LicitaVision

**Inteligencia y análisis de licitaciones públicas en Chile.**

LicitaVision es una plataforma diseñada para automatizar la consulta,
visualización y análisis de las licitaciones del Estado chileno,
facilitando a las empresas la identificación de oportunidades
comerciales a través de los datos de Mercado Público.

---

## Descripción

El proyecto surge de la necesidad de simplificar el acceso a la
información sobre contratación pública en Chile, centralizando
datos relevantes y transformándolos en información útil para
la toma de decisiones.

LicitaVision busca reducir el tiempo dedicado a la búsqueda manual
de licitaciones y facilitar el descubrimiento de oportunidades
comerciales en las distintas regiones del país.

## Funcionalidades previstas

- Consulta automatizada de licitaciones públicas.
- Búsqueda avanzada mediante palabras clave.
- Filtrado por región, categoría, organismo y estado.
- Identificación de oportunidades comerciales.
- Visualización de datos mediante dashboards interactivos.
- Análisis estadístico de la contratación pública.
- Seguimiento de licitaciones de interés.
- Notificaciones sobre nuevas oportunidades.

## Fuente de datos

La plataforma contempla la integración con la API oficial
de Mercado Público, administrada por ChileCompra.

- [Mercado Público](https://www.mercadopublico.cl/)
- [API de Mercado Público](https://api.mercadopublico.cl/)

## Objetivos

- Facilitar el acceso a la información pública.
- Optimizar la búsqueda de oportunidades comerciales.
- Promover la participación de pequeñas y medianas empresas.
- Impulsar el aprovechamiento de los datos abiertos del Estado.
- Facilitar el análisis del mercado público regional y nacional.

## Estado del proyecto

Actualmente en desarrollo.

LicitaVision es un proyecto independiente con fines educativos,
tecnológicos y de portafolio profesional.

## Autor

**Ignacio Contreras**

Estudiante de Ingeniería en Computación e Informática  
Universidad de Magallanes  
Punta Arenas, Chile.

---

LicitaVision es un proyecto independiente y no está afiliado
oficialmente a ChileCompra ni a Mercado Público.

## Arquitectura de datos

El modelo Django separa regiones, organismos y unidades compradoras, cat?logo y licitaciones en las aplicaciones `geography`, `organizations`, `catalog` y `tenders`. Las relaciones, restricciones y correspondencias con Mercado P?blico est?n documentadas en [docs/database.md](docs/database.md).

Para desarrollo, instala `pip install -r requirements-dev.txt`, configura `.env` a partir de `.env.example`, inicia PostgreSQL con `docker compose up -d` y ejecuta `python manage.py migrate` y `python -m pytest`. La cuenta PostgreSQL necesita permiso para crear la base de pruebas.

## Sincronización de licitaciones

Configure `.env`, inicie PostgreSQL y aplique las migraciones. Ejecute `python manage.py sync_tenders --code 1000-27-LP26` para una licitación, o `python manage.py sync_tenders --active --limit 10 --delay 1` para activas. Agregue `--dry-run` para validar sin guardar. Consulte [la documentación de sincronización](docs/synchronization.md) para detalles y limitaciones.

## API REST

Con PostgreSQL activo y migraciones aplicadas, ejecuta `python manage.py runserver`. Consulta `http://localhost:8000/api/v1/`, Swagger en `/api/docs/` y el esquema en `/api/schema/`. La configuraci?n, filtros, ejemplos y limitaciones est?n en [docs/api.md](docs/api.md).
