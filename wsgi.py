"""Entrada de la app en el servidor de internet (Vercel).

Vercel busca este archivo y usa la variable `app`. Todo lo secreto (DATABASE_URL,
SECRET_KEY, CODIGO_INVITACION) lo toma de las variables del servidor, nunca de git.
En la computadora la app se sigue abriendo como siempre (iniciar.bat).
"""

from app import create_app

app = create_app({"PRODUCCION": True})
