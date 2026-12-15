# DORÉ — Web Studio

Sitio inicial de DORÉ construido con Flask.

## Ejecutar

```bash
pip install -r requirements.txt
set SECRET_KEY=change-me
python app.py
```

Abrí http://127.0.0.1:5000.

## Render
Build: `pip install -r requirements.txt`
Start: `gunicorn app:app`

Este proyecto es un Web Service Python (no Static Site). Antes de usarlo con clientes, configurar secretos, base de datos persistente, CSRF, limitación de intentos y backups verificados.
