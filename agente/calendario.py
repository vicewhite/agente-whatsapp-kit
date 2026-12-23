"""Google Calendar, opcional. Tres llamadas simples a la API de Google.

Aprendido con errores reales:
- La autorizacion se hace con client_secret y sin PKCE (nos daba invalid_grant).
- Mientras la app de Google este "En prueba", el permiso vence a los 7 dias.
- Si el calendario falla, la hora queda pendiente y se le dice la verdad al
  cliente. Nunca se confirma algo que no quedo agendado.
"""
import json
import logging
import time
from datetime import datetime, timezone
from urllib.parse import urlencode

import httpx

from agente import config, datos

log = logging.getLogger("agente")
PERMISO = "https://www.googleapis.com/auth/calendar.events"
API = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
_acceso = {"token": "", "vence": 0.0}


class SinCalendario(Exception):
    pass


def disponible() -> bool:
    return bool(config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET)


def direccion_retorno() -> str:
    return config.URL_PUBLICA + "/google/retorno"


def url_permiso(estado: str) -> str:
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
        "client_id": config.GOOGLE_CLIENT_ID, "redirect_uri": direccion_retorno(),
        "response_type": "code", "scope": PERMISO, "access_type": "offline",
        "prompt": "consent", "state": estado})


async def _pedir_token(**extra) -> dict:
    async with httpx.AsyncClient(timeout=20) as c:
        r = await c.post("https://oauth2.googleapis.com/token", data={
            "client_id": config.GOOGLE_CLIENT_ID, "client_secret": config.GOOGLE_CLIENT_SECRET, **extra})
    if r.status_code != 200:
        # Google explica la causa en "error"; el largo delata una clave cortada al pegar.
        log.error("Google no entrego permiso: %s (largo del secreto: %d)",
                  r.text[:200], len(config.GOOGLE_CLIENT_SECRET))
        raise SinCalendario(r.text[:200])
    return r.json()


async def conectar(codigo: str) -> None:
    t = await _pedir_token(grant_type="authorization_code", code=codigo, redirect_uri=direccion_retorno())
    if not t.get("refresh_token") or PERMISO not in t.get("scope", ""):
        raise SinCalendario("Faltó marcar la casilla del calendario al autorizar.")
    await datos.poner_ajuste("google", json.dumps({"refresh": t["refresh_token"], "error": ""}))
    _acceso.update(token=t["access_token"], vence=time.time() + t.get("expires_in", 3600) - 120)


async def estado() -> str:
    """sin_configurar | sin_conectar | vencido | conectado"""
    if not disponible():
        return "sin_configurar"
    g = json.loads(await datos.ajuste("google") or "{}")
    return "sin_conectar" if not g.get("refresh") else "vencido" if g.get("error") else "conectado"


async def _token() -> str:
    if _acceso["token"] and time.time() < _acceso["vence"]:
        return _acceso["token"]
    g = json.loads(await datos.ajuste("google") or "{}")
    if not disponible() or not g.get("refresh"):
        raise SinCalendario("sin conectar")
    try:
        t = await _pedir_token(grant_type="refresh_token", refresh_token=g["refresh"])
    except SinCalendario as e:
        if "invalid_grant" in str(e):
            await datos.poner_ajuste("google", json.dumps({**g, "error": "vencido"}))
        raise
    _acceso.update(token=t["access_token"], vence=time.time() + t.get("expires_in", 3600) - 120)
    return t["access_token"]


async def _llamar(metodo: str, url: str, **kw) -> dict:
    token = await _token()
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.request(metodo, url, headers={"Authorization": f"Bearer {token}"}, **kw)
    except httpx.HTTPError as e:
        raise SinCalendario(str(e))
    if r.status_code in (404, 410) and metodo == "DELETE":
        return {}
    if r.status_code >= 400:
        if r.status_code == 401:
            _acceso["token"] = ""
        log.error("Google Calendar respondio %s: %s", r.status_code, r.text[:300])
        raise SinCalendario(r.text[:200])
    return r.json() if r.content else {}


def _iso(seg: int) -> str:
    return datetime.fromtimestamp(seg, timezone.utc).isoformat().replace("+00:00", "Z")


async def ocupado(desde: int, hasta: int) -> list[tuple[int, int]]:
    r = await _llamar("GET", API, params={"timeMin": _iso(desde), "timeMax": _iso(hasta),
                                          "singleEvents": "true", "maxResults": 2500})
    bloques = []
    for e in r.get("items", []):
        if e.get("status") == "cancelled" or e.get("transparency") == "transparent":
            continue
        extremos = []
        for lado in ("start", "end"):
            f = e.get(lado, {})
            d = datetime.fromisoformat((f.get("dateTime") or f.get("date")).replace("Z", "+00:00"))
            extremos.append(int((d if d.tzinfo else d.replace(tzinfo=config.zona())).timestamp()))
        bloques.append(tuple(extremos))
    return bloques


async def crear(titulo: str, detalle: str, inicio: int, fin: int) -> dict:
    return await _llamar("POST", API, json={
        "summary": titulo, "description": detalle,
        "start": {"dateTime": _iso(inicio), "timeZone": config.negocio()["zona_horaria"]},
        "end": {"dateTime": _iso(fin), "timeZone": config.negocio()["zona_horaria"]},
        "reminders": {"useDefault": False, "overrides": [
            {"method": "popup", "minutes": 30}, {"method": "email", "minutes": 60}]}})


async def borrar(evento_id: str) -> None:
    await _llamar("DELETE", f"{API}/{evento_id}")
