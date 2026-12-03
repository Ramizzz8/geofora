# GEOFORA · Fase 4 — Usuarios

> Fecha: 2026-12-03 · Autor: Andrés · Estado: hecho y desplegado
> Parte de `2026-10-30-geofora-v3-design.md` §4: cuentas con correo y contraseña, roles usuario y administrador, países seguidos, descargar y borrar la cuenta. Cubre los RA4 y RA6 de Servidor.

## 1. Qué podrá hacer cada uno

| Quién | Qué puede hacer |
|---|---|
| Visitante | Todo lo que hay hoy, sin cuenta: la cuenta es opcional |
| Usuario | Seguir países, ver «Mis países» con lo nuevo desde su última visita, cambiar su contraseña, descargar sus datos y borrar su cuenta |
| Administrador | Lo anterior y un panel con usuarios, altas, países más seguidos y estado de la carga de noticias; cambiar el rol de un usuario o borrarlo |

**«Mis países»** responde al uso diario previsto en el diseño v3: cada país seguido con sus noticias de 24 h, cuántas hay nuevas desde la última visita, el tema del que más se habla y sus tres titulares más relevantes.

## 2. Decisiones

- **Sin correo electrónico en esta fase.** El registro no verifica la dirección y no se puede recuperar una contraseña olvidada. Enviar correos exige un proveedor (el diseño v3 lo deja para las alertas, Fase 7). Mientras tanto, un administrador puede borrar la cuenta y la persona se registra de nuevo.
- **Contraseñas con scrypt** (biblioteca estándar de Python): sal aleatoria por usuario. Se exige un mínimo de 8 caracteres.
- **Sesiones en el servidor:**
  - La cookie guarda un token aleatorio y la base de datos solo su huella SHA-256: una copia robada de la base de datos no sirve para entrar.
  - La cookie es `HttpOnly` (JavaScript no puede leerla), `Secure` (solo por HTTPS) y `SameSite=Lax` (otra web no puede enviar peticiones con ella).
  - Cada sesión dura 30 días. Cerrar sesión la borra, y cambiar la contraseña borra las demás sesiones.
- **Protección contra ataques:**
  - Las peticiones que cambian algo deben ser JSON y, si traen cabecera `Origin`, venir de la propia web. Junto con `SameSite`, esto frena las peticiones falsificadas desde otras webs (CSRF).
  - Tras 5 intentos de entrar fallidos en 15 minutos con el mismo correo o desde la misma IP, se bloquea un rato (respuesta 429). El recuento se guarda en memoria y la IP no se guarda en disco.
  - El mensaje de error no dice si el correo existe o no.
  - La IP real llega de Caddy (`X-Forwarded-For`). El registro de accesos de uvicorn está desactivado para que esa IP no quede escrita en ningún sitio.
- **El primer administrador** se nombra con un script en el servidor (`python -m app.make_admin correo`), nunca desde la web.
- **El administrador no puede quitarse su propio rol ni borrarse a sí mismo**, para que nunca quede la web sin administrador.
- **Datos mínimos (RGPD):**
  - Se guarda el correo, la huella de la contraseña, el rol, las fechas de alta y de última visita y los países seguidos. No se pide nombre.
  - Al registrarse hay que aceptar la política de privacidad.
  - Descargar los datos genera un JSON; borrar la cuenta pide la contraseña y elimina todo al momento.
- **La página legal se actualiza:** deja de ser cierto que la web no tiene usuarios ni cookies. La cookie de sesión es técnica y necesaria, así que no hace falta un aviso de cookies.

## 3. API

| Método y ruta | Quién | Qué hace |
|---|---|---|
| `POST /api/auth/register` | Cualquiera | Crea la cuenta y abre sesión. Pide `{email, password, accept_privacy}` |
| `POST /api/auth/login` · `POST /api/auth/logout` | Cualquiera | Abre o cierra la sesión |
| `GET /api/me` | Cualquiera | Correo, rol, fechas y países seguidos (`null` si no hay sesión, para no dejar un error en la consola de cada visitante) |
| `PUT` · `DELETE /api/me/follows/{iso3}` | Usuario | Seguir o dejar de seguir un país |
| `GET /api/me/feed` | Usuario | «Mis países» |
| `POST /api/me/password` | Usuario | Cambia la contraseña; pide la actual |
| `GET /api/me/export` | Usuario | Descarga sus datos en JSON |
| `DELETE /api/me` | Usuario | Borra la cuenta; pide la contraseña |
| `GET /api/admin/stats` · `GET /api/admin/users` | Administrador | Datos del panel |
| `PATCH` · `DELETE /api/admin/users/{id}` | Administrador | Cambia el rol de un usuario o lo borra |

## 4. Web

- **Arriba a la derecha:** «Entrar» o, con sesión, un menú con «Mis países», «Mi cuenta», «Administración» (solo administradores) y «Salir».
- **Rutas en español:** `/entrar`, `/mis-paises`, `/cuenta` y `/admin`, como paneles sobre el globo, igual que la ficha de un país.
- **En la ficha de cada país**, un botón «Seguir». Si no hay sesión, lleva a `/entrar` y vuelve al país.
- **Todo en español e inglés.**

## 5. Fuera de esta fase

- Verificar el correo, recuperar la contraseña y las alertas por correo (Fase 7).
- Entrar con Google u otras cuentas.
- Autenticación en dos pasos.
