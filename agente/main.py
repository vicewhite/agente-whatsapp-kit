"""Servidor: recibe los mensajes, conecta Google Calendar y muestra el panel."""
import hmac
import html
import logging
import secrets
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

from agente import calendario, config, datos, flujo, panel, whatsapp

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("agente")


class _SinClave(logging.Filter):
    """La direccion del webhook lleva una clave: que no quede escrita en los registros."""
    def filter(self, r):
        if r.args and len(r.args) >= 3 and "/webhook/" in str(r.args[2]):
            r.args = (*r.args[:2], "/webhook/***", *r.args[3:])
        return True


logging.getLogger("uvicorn.access").addFilter(_SinClave())


@asynccontextmanager
async def inicio(app: FastAPI):
    config.revisar_entorno()
    config.negocio(), config.conocimiento()
    await datos.preparar()
    log.info("Agente listo: %s", config.negocio()["negocio"]["nombre"])
    yield


app = FastAPI(lifespan=inicio, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(SessionMiddleware, secret_key=config.CLAVE_SESION or secrets.token_hex(32),
                   https_only=config.URL_PUBLICA.startswith("https"), same_site="lax", max_age=7 * 86400)
app.include_router(panel.rutas)


@app.get("/salud")
async def salud():
    return {"estado": "ok"}


@app.post("/webhook/{clave}")
async def webhook(clave: str, request: Request):
    if not hmac.compare_digest(clave.encode(), config.token_webhook().encode()):
        raise HTTPException(404)
    try:
        cuerpo = await request.json()
        entrantes = whatsapp.leer(cuerpo) if isinstance(cuerpo, dict) else []
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(400)
    # Se contesta al tiro y se trabaja despues: si uno se demora, el proveedor reenvia el mensaje.
    for m in entrantes:
        flujo.lanzar(flujo.recibir(m))
    return {"recibidos": len(entrantes)}


@app.get("/google/conectar")
async def google_conectar(request: Request):
    if not panel.dentro(request):
        return RedirectResponse("/entrar")
    if not calendario.disponible():
        raise HTTPException(400, "Faltan GOOGLE_CLIENT_ID y GOOGLE_CLIENT_SECRET.")
    request.session["google"] = secrets.token_urlsafe(24)
    return RedirectResponse(calendario.url_permiso(request.session["google"]))


@app.get("/google/retorno")
async def google_retorno(request: Request, code: str = "", state: str = ""):
    esperado = request.session.pop("google", "")
    if not panel.dentro(request) or not esperado or not hmac.compare_digest(state.encode(), esperado.encode()):
        raise HTTPException(400, "La autorización no empezó en este panel. Vuelve a intentarlo desde ahí.")
    try:
        await calendario.conectar(code)
    except calendario.SinCalendario:
        return RedirectResponse("/panel?google=error")
    return RedirectResponse("/panel?google=ok")


@app.get("/", response_class=HTMLResponse)
@app.get("/privacidad", response_class=HTMLResponse)
async def privacidad():
    """Pagina publica. Sirve para informar a los clientes y la pide Google al publicar la app."""
    n = config.negocio()
    ne, e = n["negocio"], lambda x: html.escape(str(x))
    contacto = ne.get("correo") or "el mismo WhatsApp"
    campos = ", ".join(e(c["etiqueta"]).lower() for c in n["ficha"])
    cal = "<p>Las horas agendadas se anotan en el Google Calendar del negocio. Ese permiso se usa solo para ver, crear y borrar eventos.</p>" if n["agenda"]["activa"] else ""
    return f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(ne['nombre'])} · Privacidad</title><style>body{{font:17px/1.6 system-ui,sans-serif;max-width:680px;margin:48px auto;padding:0 20px;color:#1b2333}}h1{{line-height:1.2}}</style>
<h1>{e(ne['nombre'])}: asistente de WhatsApp</h1>
<p>Atendemos WhatsApp con un asistente automático con inteligencia artificial. Una persona del equipo puede leer y continuar la conversación.</p>
<p><strong>Qué guardamos:</strong> tu número, los mensajes y los datos que nos des ({campos}).</p>
<p><strong>Para qué:</strong> responderte, coordinar y darte seguimiento. No vendemos tus datos.</p>
<p><strong>Quién los procesa por nosotros:</strong> Whapi.cloud (mensajería), Anthropic (inteligencia artificial) y Render (servidor).</p>{cal}
<p><strong>Tus derechos:</strong> puedes pedir una copia, corregir o borrar tus datos escribiendo a {e(contacto)}.</p></html>"""
