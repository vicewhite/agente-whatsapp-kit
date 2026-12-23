"""Panel del negocio: conversaciones, ficha, etapas, pausa y calendario."""
import csv
import hmac
import io
import json
import time
from datetime import datetime

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from jinja2 import Environment

from agente import agenda, calendario, config, datos

rutas = APIRouter()
_fallos: list[float] = []
SIEMPRE = 4102444800  # año 2100

# autoescape es obligatorio: los nombres y mensajes los escriben desconocidos.
_j = Environment(autoescape=True)
_BASE = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{{ negocio }} · Panel</title><style>
:root{--f:#0b1120;--c:#131c31;--l:#26324d;--t:#eaf0ff;--m:#9aa8c7;--a:#2f7eff;--v:#4ae68a;--n:#ffa23a;--r:#ff8080}
*{box-sizing:border-box}body{margin:0;background:var(--f);color:var(--t);font:16px/1.5 system-ui,sans-serif}
a{color:#7fb0ff}main{max-width:1000px;margin:auto;padding:20px 16px 60px}h1{font-size:22px;margin:0}h2{font-size:17px;margin:0 0 12px}
header{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;margin-bottom:20px}
.caja{background:var(--c);border:1px solid var(--l);border-radius:12px;padding:16px;margin-bottom:16px}
.m{color:var(--m);font-size:14px}.nums{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}
.nums a{flex:1 1 110px;text-decoration:none;color:var(--t);background:var(--c);border:1px solid var(--l);border-radius:10px;padding:10px 12px}
.nums a.on{border-color:var(--a)}.nums b{display:block;font-size:22px}.nums span{font-size:13px;color:var(--m)}
.fila{display:flex;gap:12px;align-items:center;justify-content:space-between;padding:13px 0;border-top:1px solid var(--l);text-decoration:none;color:var(--t)}
.fila:first-of-type{border-top:0}.e{font-size:12.5px;padding:3px 9px;border-radius:20px;background:#223052;white-space:nowrap}
.e.agendado{background:#143d2a;color:var(--v)}.e.necesita_persona{background:#4a2f10;color:var(--n)}
.b,button{font:inherit;font-size:15px;font-weight:600;min-height:42px;padding:8px 15px;border-radius:9px;border:1px solid var(--l);background:#1b2743;color:var(--t);cursor:pointer;text-decoration:none;display:inline-flex;align-items:center}
.b.p,button.p{background:var(--a);border-color:var(--a)}button.r{color:var(--r)}
input,select{font:inherit;width:100%;min-height:44px;padding:8px 12px;border-radius:9px;border:1px solid var(--l);background:var(--f);color:var(--t)}
form.l{display:flex;gap:8px;flex-wrap:wrap}form.l select{flex:1;width:auto}.dos{display:grid;grid-template-columns:1fr 1.4fr;gap:16px;align-items:start}
@media(max-width:760px){.dos{grid-template-columns:1fr}}dl{margin:0}dt{color:var(--m);font-size:13px}dd{margin:0 0 10px;overflow-wrap:anywhere}
.chat{display:flex;flex-direction:column;gap:8px;max-height:70vh;overflow:auto}.g{max-width:85%;padding:9px 13px;border-radius:12px;background:#1d2946;white-space:pre-wrap;overflow-wrap:anywhere}
.g.agente{align-self:flex-end;background:#174390}.g.persona{align-self:flex-end;background:#1c5135}.g small{display:block;color:#b8c5e4;font-size:12px}
code{display:block;overflow-wrap:anywhere;background:var(--f);padding:10px;border-radius:8px;font-size:13.5px}.av{border-color:var(--n)}
:focus-visible{outline:2px solid #fff;outline-offset:2px}</style></head><body><main>"""

_ENTRAR = _j.from_string(_BASE + """<div style="max-width:340px;margin:16vh auto"><form class="caja" method="post" action="/entrar">
<h1>{{ negocio }}</h1><p class="m">Panel del agente de WhatsApp</p>{% if error %}<p style="color:var(--r)">{{ error }}</p>{% endif %}
<label for="k">Contraseña</label><input id="k" type="password" name="clave" autocomplete="current-password" required autofocus>
<button class="p" style="width:100%;justify-content:center;margin-top:12px">Entrar</button></form></div></main></body></html>""")

_LISTA = _j.from_string(_BASE + """<header><h1>{{ negocio }}</h1><div class="l" style="display:flex;gap:8px">
<a class="b" href="/panel/exportar.csv">Exportar</a><a class="b" href="/salir">Salir</a></div></header>
{% if aviso %}<div class="caja {{ 'av' if aviso[0] else '' }}">{{ aviso[1] }}</div>{% endif %}
{% if con_agenda and google != 'conectado' %}<div class="caja av"><h2>Google Calendar</h2>
{% if google == 'vencido' %}<p>El permiso venció y las horas nuevas quedan pendientes. Vuelve a conectarlo. Si pasa cada 7 días, publica tu app en Google (está en la guía).</p><a class="b p" href="/google/conectar">Volver a conectar</a>
{% elif google == 'sin_conectar' %}<p>Falta autorizar tu calendario. Mientras tanto, las horas quedan pendientes de que tú las confirmes.</p><a class="b p" href="/google/conectar">Conectar Google Calendar</a>
{% else %}<p class="m">No está configurado. Las horas se guardan aquí y quedan pendientes de que tú las confirmes.</p>{% endif %}</div>{% endif %}
<div class="nums"><a href="/panel" class="{{ '' if filtro else 'on' }}"><b>{{ total }}</b><span>Todos</span></a>
{% for k, v in etapas.items() %}<a href="/panel?etapa={{ k }}" class="{{ 'on' if filtro == k else '' }}"><b>{{ cuenta.get(k, 0) }}</b><span>{{ v }}</span></a>{% endfor %}</div>
{% if citas %}<div class="caja"><h2>Próximas horas</h2>{% for c in citas %}<a class="fila" href="/panel/c/{{ c.tel }}"><span>{{ c.cuando }}<br><span class="m">{{ c.quien }}{{ ' · ' + c.detalle if c.detalle else '' }}</span></span><span class="e {{ 'agendado' if c.estado == 'confirmada' else 'necesita_persona' }}">{{ c.estado }}</span></a>{% endfor %}</div>{% endif %}
<div class="caja"><h2>Conversaciones</h2>{% for c in filas %}<a class="fila" href="/panel/c/{{ c.tel }}"><span>{{ c.quien }}<br><span class="m">{{ c.tel }} · {{ c.cuando }}{{ ' · en pausa' if c.pausa else '' }}</span></span><span class="e {{ c.etapa }}">{{ etapas.get(c.etapa, c.etapa) }}</span></a>
{% else %}<p class="m">Todavía no hay conversaciones aquí. Escríbele al número desde otro teléfono para probar.</p>{% endfor %}</div>
<details class="caja"><summary>Dirección para conectar WhatsApp (webhook)</summary><p class="m">Pégala en Whapi. Trátala como una contraseña: no la compartas.</p><code>{{ webhook }}</code></details>
</main></body></html>""")

_FICHA = _j.from_string(_BASE + """<header><div><a href="/panel">← Volver</a><h1>{{ quien }}</h1></div><span class="e {{ c.etapa }}">{{ etapas.get(c.etapa, c.etapa) }}</span></header>
{% if c.etapa == 'necesita_persona' %}<div class="caja av"><b>Necesita que le escribas.</b> {{ c.motivo or '' }}</div>{% endif %}
<div class="dos"><div><div class="caja"><dl><dt>WhatsApp</dt><dd>{% if numero %}<a href="https://wa.me/{{ c.telefono }}" target="_blank" rel="noopener">+{{ c.telefono }}</a>{% else %}Número oculto{% endif %}</dd>
{% for k, v in ficha %}<dt>{{ k }}</dt><dd>{{ v or '—' }}</dd>{% endfor %}</dl></div>
{% for x in citas %}<div class="caja"><b>{{ x.cuando }}</b> <span class="m">{{ x.estado }}</span><p class="m">{{ x.detalle }}</p>{% if x.url %}<a href="{{ x.url }}" target="_blank" rel="noopener">Ver en Calendar</a>{% endif %}
{% if x.estado == 'pendiente' %}<form method="post" action="/panel/c/{{ c.telefono }}/confirmar"><button name="cita" value="{{ x.id }}">Marcar como confirmada</button></form>{% endif %}</div>{% endfor %}
<div class="caja"><form class="l" method="post" action="/panel/c/{{ c.telefono }}/etapa"><select name="etapa" aria-label="Etapa">{% for k, v in etapas.items() %}<option value="{{ k }}" {{ 'selected' if k == c.etapa else '' }}>{{ v }}</option>{% endfor %}</select><button>Guardar</button></form></div>
<div class="caja"><p class="m">{{ 'El agente está en pausa en este chat.' if pausa else 'El agente responde en este chat.' }}</p>
<form method="post" action="/panel/c/{{ c.telefono }}/pausa"><button class="{{ 'p' if pausa else '' }}" name="pausar" value="{{ 0 if pausa else 1 }}">{{ 'Reactivar al agente' if pausa else 'Pausar al agente aquí' }}</button></form></div>
<div class="caja"><form method="post" action="/panel/c/{{ c.telefono }}/borrar" onsubmit="return confirm('Se borran la conversación y los datos. No se puede deshacer.')"><button class="r">Borrar sus datos</button></form></div></div>
<div class="caja"><h2>Conversación</h2><div class="chat">{% for m in mensajes %}<div class="g {{ m.rol }}"><small>{{ m.quien }} · {{ m.cuando }}</small>{{ m.texto }}</div>{% endfor %}</div></div></div>
</main></body></html>""")


def dentro(request: Request) -> bool:
    return bool(request.session.get("dentro"))


def _exigir(request: Request) -> None:
    if not dentro(request):
        raise HTTPException(303, headers={"Location": "/entrar"})


def _hora(seg: int) -> str:
    return datetime.fromtimestamp(seg, config.zona()).strftime("%d-%m %H:%M")


def _quien(c) -> str:
    return json.loads(c.ficha or "{}").get("nombre") or c.nombre_whatsapp or "Sin nombre"


def _nombre() -> str:
    return config.negocio()["negocio"]["nombre"]


@rutas.get("/entrar", response_class=HTMLResponse)
async def entrar(request: Request):
    return RedirectResponse("/panel") if dentro(request) else _ENTRAR.render(negocio=_nombre())


@rutas.post("/entrar")
async def entrar_post(request: Request, clave: str = Form("")):
    ahora = time.time()
    _fallos[:] = [t for t in _fallos if t > ahora - 600]
    if len(_fallos) >= 10:
        return HTMLResponse(_ENTRAR.render(negocio=_nombre(), error="Demasiados intentos. Espera 10 minutos."), 429)
    if not hmac.compare_digest(clave.encode(), config.PANEL_CLAVE.encode()):
        _fallos.append(ahora)
        return HTMLResponse(_ENTRAR.render(negocio=_nombre(), error="Contraseña incorrecta."), 401)
    request.session["dentro"] = True
    return RedirectResponse("/panel", 303)


@rutas.get("/salir")
async def salir(request: Request):
    request.session.clear()
    return RedirectResponse("/entrar")


@rutas.get("/panel", response_class=HTMLResponse)
async def lista(request: Request, etapa: str = "", google: str = ""):
    _exigir(request)
    todos = await datos.contactos()
    por_tel = {c.telefono: c for c in todos}
    cuenta: dict[str, int] = {}
    for c in todos:
        cuenta[c.etapa] = cuenta.get(c.etapa, 0) + 1
    aviso = {"ok": (False, "Google Calendar quedó conectado."),
             "error": (True, "Google no entregó el permiso. Revisa que hayas marcado la casilla del calendario y que el Client secret esté completo.")}.get(google)
    citas = [dict(tel=x.telefono, cuando=agenda.en_palabras(x.inicio), estado=x.estado, detalle=x.detalle,
                  quien=_quien(por_tel[x.telefono])) for x in await datos.citas(desde=int(time.time())) if x.telefono in por_tel]
    return _LISTA.render(
        negocio=_nombre(), etapas=datos.ETAPAS, cuenta=cuenta, total=len(todos), filtro=etapa, aviso=aviso,
        con_agenda=config.negocio()["agenda"]["activa"], google=await calendario.estado(), citas=citas[:20],
        webhook=f"{config.URL_PUBLICA}/webhook/{config.token_webhook()}",
        filas=[dict(tel=c.telefono, quien=_quien(c), etapa=c.etapa, cuando=_hora(c.actividad),
                    pausa=c.pausado_hasta > time.time()) for c in todos if not etapa or c.etapa == etapa][:300])


@rutas.get("/panel/exportar.csv")
async def exportar(request: Request):
    _exigir(request)
    campos = config.negocio()["ficha"]

    def seguro(x) -> str:  # Excel ejecuta como formula lo que parte con estos signos
        x = str(x or "")
        return "'" + x if x[:1] in "=+-@\t\r" else x
    s = io.StringIO()
    w = csv.writer(s, delimiter=";")
    w.writerow(["WhatsApp", "Etapa", "Última actividad"] + [c["etiqueta"] for c in campos])
    for c in await datos.contactos():
        f = json.loads(c.ficha or "{}")
        w.writerow([seguro(c.telefono), datos.ETAPAS.get(c.etapa, c.etapa), _hora(c.actividad)]
                   + [seguro(f.get(x["clave"])) for x in campos])
    return Response("\ufeff" + s.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="contactos.csv"'})


async def _buscar(telefono: str):
    c = next((x for x in await datos.contactos() if x.telefono == telefono), None)
    if c is None:
        raise HTTPException(404)
    return c


@rutas.get("/panel/c/{telefono}", response_class=HTMLResponse)
async def ver(request: Request, telefono: str):
    _exigir(request)
    c = await _buscar(telefono)
    f = json.loads(c.ficha or "{}")
    quien = {"cliente": "Cliente", "agente": "Agente", "persona": "Equipo"}
    return _FICHA.render(
        negocio=_nombre(), c=c, quien=_quien(c), etapas=datos.ETAPAS, pausa=c.pausado_hasta > time.time(),
        numero=c.telefono.isdigit(), ficha=[(x["etiqueta"], f.get(x["clave"])) for x in config.negocio()["ficha"]],
        citas=[dict(id=x.id, cuando=agenda.en_palabras(x.inicio), estado=x.estado, detalle=x.detalle, url=x.evento_url)
               for x in await datos.citas(telefono, desde=int(time.time()))],
        mensajes=[dict(rol=m.rol, quien=quien.get(m.rol, m.rol), texto=m.texto, cuando=_hora(m.creado))
                  for m in await datos.historial(telefono, 300)])


@rutas.post("/panel/c/{telefono}/etapa")
async def etapa(request: Request, telefono: str, etapa: str = Form(...)):
    _exigir(request)
    if etapa not in datos.ETAPAS:
        raise HTTPException(400)
    await datos.cambiar(telefono, etapa=etapa)
    return RedirectResponse(f"/panel/c/{telefono}", 303)


@rutas.post("/panel/c/{telefono}/pausa")
async def pausa(request: Request, telefono: str, pausar: int = Form(...)):
    _exigir(request)
    c = await _buscar(telefono)
    cambios = {"pausado_hasta": SIEMPRE if pausar else 0}
    if not pausar and c.etapa == "necesita_persona":
        cambios["etapa"] = "en_conversacion"
    await datos.cambiar(telefono, **cambios)
    return RedirectResponse(f"/panel/c/{telefono}", 303)


@rutas.post("/panel/c/{telefono}/confirmar")
async def confirmar(request: Request, telefono: str, cita: int = Form(...)):
    _exigir(request)
    if any(x.id == cita for x in await datos.citas(telefono)):
        await datos.cambiar_cita(cita, estado="confirmada")
    return RedirectResponse(f"/panel/c/{telefono}", 303)


@rutas.post("/panel/c/{telefono}/borrar")
async def borrar(request: Request, telefono: str):
    _exigir(request)
    for x in await datos.citas(telefono, desde=int(time.time())):
        if x.evento_id:
            try:
                await calendario.borrar(x.evento_id)
            except calendario.SinCalendario:
                pass
    await datos.borrar_contacto(telefono)
    return RedirectResponse("/panel", 303)
