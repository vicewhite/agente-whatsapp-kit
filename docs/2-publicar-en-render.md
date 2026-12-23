# 2. Publicar en Render

## A. Subir a GitHub

1. La persona crea en github.com un repositorio **Private**, vacío (sin README), por ejemplo `mi-agente`.
2. Si bajaste el kit con `git clone` en vez del ZIP, corre antes `git remote rename origin kit`. Así tu agente se sube a tu repositorio y no al nuestro. No uses "Fork": quedaría público, con los datos de tu negocio a la vista.
3. Claude ejecuta, uno por uno:

```
git init -b main
git add .
git status
git commit -m "Mi agente de WhatsApp"
git remote add origin https://github.com/USUARIO/mi-agente.git
git push -u origin main
```

En `git status` debe aparecer `negocio.yaml` y **no** debe aparecer `.env`. La primera vez se abre el navegador para iniciar sesión en GitHub.

## B. Crear el servidor

El archivo `render.yaml` crea solo el servidor y la base de datos.

1. En whapi.cloud crea primero el canal y copia su token (documento 3, parte A).
2. En render.com: **New → Blueprint**, conecta GitHub y elige el repositorio.
3. Render pide tres valores: `ANTHROPIC_API_KEY`, `WHAPI_TOKEN` y `PANEL_CLAVE` (inventa una contraseña de 10 caracteres o más y guárdala).
4. Revisa el costo que muestra y confirma. Pide una tarjeta: servidor US$7, base de datos US$6 más el almacenamiento.
5. Espera a que diga **Live** (unos 5 minutos).

## C. Comprobar

- `https://TU-SERVICIO.onrender.com/salud` responde `{"estado":"ok"}`.
- `https://TU-SERVICIO.onrender.com/panel` pide la contraseña y entra.

Si no parte, abre **Logs** (Registros). El mensaje dice qué falta.

## Por qué no los planes gratis

El servidor gratis se duerme y el primer cliente espera cerca de un minuto. La base de datos gratis vence a los 30 días y después se borra con todas las conversaciones.
