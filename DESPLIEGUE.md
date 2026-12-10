# Despliegue en Render (plan gratuito)

Esta guía explica, paso a paso, cómo publicar Crónicas de Resistencia en
internet usando Render. El despliegue se hace a mano desde el panel de Render;
el proyecto ya trae todo lo necesario para arrancar.

La aplicación es un solo servicio: FastAPI sirve la API (`/api/...`) y las
páginas de `static/`. Es el único que habla con Supabase; el navegador nunca
recibe la clave de servicio.

## 1. Antes de empezar

1. **Comprueba la región de Supabase.** Entra al panel de Supabase, abre
   *Project Settings → General* y mira la región del proyecto. Al crear el
   servicio en Render elige la región más cercana a esa. Si están lejos, cada
   consulta tarda más y el ranking puede ir lento.
2. **Usa un repositorio privado de GitHub.** El código no contiene claves, pero
   es mejor que el repositorio no sea público.
3. **Confirma que no hay secretos en el repositorio.** En la carpeta del
   proyecto ejecuta:

   ```powershell
   git ls-files | findstr /i "\.env"
   ```

   No debe listar nada: el archivo `.env` se queda solo en tu computadora. La
   clave de servicio de Supabase y la clave del docente se configuran
   únicamente como variables de entorno en Render.
4. Ten a mano la URL y la clave de servicio de Supabase (las mismas del `.env`
   local) y prepara una **clave nueva** para el docente en Render, de al menos
   16 caracteres y distinta de la local.

## 2. Crear el servicio en Render

1. Entra a <https://render.com> e inicia sesión.
2. Pulsa **New → Web Service**.
3. Conecta tu cuenta de GitHub y elige el repositorio del proyecto.
4. Completa el formulario:
   - **Name:** el nombre que quieras (por ejemplo `cronicas-resistencia`).
   - **Region:** la más cercana a la región de Supabase.
   - **Branch:** `main`.
   - **Runtime:** `Python 3`.
   - **Instance Type:** `Free`.
   - **Build Command:**

     ```text
     uv sync --frozen --no-dev
     ```

   - **Start Command:**

     ```text
     uv run --no-sync uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"
     ```

   - **Health Check Path:** `/api/salud`.
5. En **Environment Variables** agrega estas variables (nombre y valor):

   | Variable | Valor |
   | --- | --- |
   | `SUPABASE_URL` | La URL del proyecto de Supabase. |
   | `SUPABASE_SERVICE_KEY` | La clave de servicio de Supabase. |
   | `DOCENTE_CLAVE` | Una clave **nueva**, larga (mínimo 16 caracteres) y distinta de la local. |
   | `DOCS_ACTIVAS` | `false` (oculta `/docs`, `/redoc` y `/openapi.json`). |
   | `PYTHON_VERSION` | `3.13` (obligatoria). |

   `PYTHON_VERSION` es obligatoria: el valor por defecto de Render es una
   versión más nueva y el proyecto pide Python 3.13.

   La clave de servicio de Supabase **solo** va en las variables de Render,
   nunca en el repositorio ni en un archivo del proyecto.
6. Pulsa **Create Web Service** y espera a que termine el primer despliegue.

No se necesita `requirements.txt` ni `.python-version`: Render instala con
`uv.lock` y la versión de Python sale de `PYTHON_VERSION`.

### Variables opcionales

- `DOCS_ACTIVAS`: por defecto `true`. Con `false` (recomendado en producción)
  se apagan la documentación interactiva y el esquema OpenAPI, y se envía la
  cabecera `Content-Security-Policy`. Se considera `false` si el valor, sin
  espacios y en minúsculas, es `false`, `0`, `no` u `off`.
- `LIMITE_INTENTOS_DOCENTE`: por defecto `10`. Es el máximo de intentos
  fallidos con la clave del docente dentro de una ventana de 5 minutos por IP.
  Si el valor no es un entero mayor o igual a 1, se usa `10`.

## 3. Primer arranque y comprobación

1. Abre la URL pública que Render muestra arriba del panel
   (`https://TU-SERVICIO.onrender.com`). Si el servicio estaba dormido, espera
   hasta un minuto.
2. Comprueba que la página de ingreso carga y que el ranking responde.
3. Desde tu computadora, en la carpeta del proyecto, ejecuta:

   ```powershell
   uv run python scripts/probar_despliegue.py https://TU-SERVICIO.onrender.com --sin-docs
   ```

   El script es de solo lectura (no escribe en la base), nunca lee el `.env` y
   comprueba: que el servicio despierte, las páginas públicas, los recursos,
   el ranking sin datos privados, las respuestas 401 sin credenciales, las
   cabeceras de seguridad y que la documentación esté apagada.
4. Si todo sale en verde, entra a `/docente/login.html` con la clave que
   configuraste en Render.

## 4. Plan gratuito: qué debes saber

- El servicio **se duerme tras 15 minutos sin visitas**. La primera visita
  después de dormir tarda cerca de un minuto en responder; las siguientes ya
  van normales.
- **Abre la aplicación unos 10 minutos antes de la clase** para que despierte.
- Las brigadas **no pierden datos** cuando el servicio duerme: todo vive en
  Supabase, no en la memoria de Render.
- El proyecto gratuito de Supabase **se pausa tras una semana de poca
  actividad**. La víspera de la clase entra al panel de Supabase y comprueba
  que esté activo (si está pausado, reactívalo desde el panel).

## 5. Lista de la víspera de clase

- [ ] Supabase está activo (no pausado) y la Data API está encendida.
- [ ] Abre la URL pública y espera a que despierte.
- [ ] `uv run python scripts/probar_despliegue.py https://TU-SERVICIO.onrender.com --sin-docs`
      sale en verde.
- [ ] Entra al panel del docente con la clave configurada en Render.
- [ ] Crea las brigadas reales y anota sus códigos.
- [ ] Imprime los códigos para repartirlos.
- [ ] Activa solo las misiones que se vayan a usar.
- [ ] Abre `/ranking.html` en el proyector.

## 6. Antes de la clase: borrar las brigadas de prueba

Las brigadas `PRUEBA-1` a `PRUEBA-4` son datos de prueba y no tienen
respuestas, así que se pueden borrar.

1. Entra a `/docente/brigadas.html`.
2. En cada una de las cuatro brigadas de prueba pulsa **Borrar brigada** y
   confirma.

Hazlo **al final**, después de terminar las pruebas: los scripts del proyecto
(`probar_brigadas.py`, `probar_misiones.py`, `probar_respuestas.py`,
`probar_docente.py`, `probar_ranking.py`, `probar_listado.py`,
`probar_frontend.py`, `verificar_base.py` y `simular_clase.py`) esperan esas
cuatro brigadas y fallarán por diseño si ya no existen. Si necesitas volver a
probarlos, vuelve a cargar los datos con el SQL del proyecto.

## 7. Después de la clase

1. Entra a `/docente/cierre.html`, revisa cuántas respuestas quedan por
   calificar y **cierra el juego**. Cerrar no impide seguir calificando.
2. Exporta o imprime los resultados desde `/docente/resultados.html`.
3. Si quieres reutilizar el proyecto, en el SQL Editor de Supabase ejecuta:

   ```sql
   update misiones set activa = false;
   ```

## 8. Si algo falla

- **503 de la base de datos.** Revisa si el proyecto de Supabase está pausado
  y confirma que la Data API está activada en el panel de Supabase.
- **El sitio no carga o tarda.** Puede estar dormido: espera cerca de un
  minuto y vuelve a abrir la URL.
- **429 en el panel del docente.** Es el límite de intentos fallidos: espera
  5 minutos y vuelve a escribir la clave con cuidado.
- **Versión de Python incorrecta.** Revisa que `PYTHON_VERSION` sea `3.13` en
  las variables de Render y vuelve a desplegar.
- **La documentación responde 404.** Es lo esperado con `DOCS_ACTIVAS=false`.
