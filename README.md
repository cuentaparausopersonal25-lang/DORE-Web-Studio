# DORÉ — Web Studio

Estudio creativo digital construido con Flask. Incluye página principal, catálogo filtrable de conceptos, páginas de demostración, explorador 3D, personalizador visual, servicios, contacto y panel administrativo opcional.

## Desarrollo local (Windows CMD)

```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
set SECRET_KEY=una-clave-larga-y-aleatoria
set ADMIN_PASSWORD=una-contrasena-larga-y-unica
python app.py
```

Abrí http://127.0.0.1:5000.

## Publicar en Render

Es un **Web Service de Flask**, no un Static Site.

- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:app`
- Health check: `/health`
- Python: 3.12.8

Variables de entorno:
- `SECRET_KEY`: clave larga, aleatoria y privada.
- `ADMIN_PASSWORD`: contraseña única para habilitar el panel privado en `/admin`.

No compartas estos valores ni los guardes en GitHub. Si el servicio ya existe, agregá `ADMIN_PASSWORD` manualmente en Render → Environment y guardá los cambios.

## Funciones

- Diseño adaptable, modo claro/oscuro, navegación móvil y animaciones con respeto a preferencias de movimiento.
- Catálogo de 100 conceptos iniciales (10 categorías × 10 estilos), búsqueda y filtros.
- Rueda exploratoria 3D y personalizador conceptual con resumen copiable.
- Demostraciones marcadas claramente como conceptos, sin atribuirlas a clientes reales.
- Panel administrativo opcional para agregar, ocultar y eliminar conceptos.
- Cabeceras de seguridad, protección CSRF para formularios administrativos, cookies de sesión protegidas, sitemap, robots y página 404.

## Límites importantes antes de operar comercialmente

- El panel requiere `ADMIN_PASSWORD`. Sin esa variable permanece deshabilitado.
- La base SQLite es local. En Render Free, el sistema de archivos puede ser efímero; los datos del panel pueden perderse al reiniciar o desplegar. Para persistencia real, conectar una base de datos administrada o un disco persistente y configurar backups.
- No hay todavía pagos, checkout, formulario público de pedidos, CRM, seguimiento de clientes ni copias de seguridad automáticas. No se debe anunciar esas funciones como disponibles.
- Los conceptos generados son demostraciones visuales, no 100 proyectos únicos ni trabajos de clientes.
- Revisar enlaces, textos, accesibilidad y comportamiento en móvil antes de presentar el sitio a clientes.

## Contacto configurado

WhatsApp: https://wa.me/5493874833799  
Email: maxpedvasc22@gmail.com  
Instagram: https://instagram.com/dore.studio
