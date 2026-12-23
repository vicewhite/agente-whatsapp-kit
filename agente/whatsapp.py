"""El cable a WhatsApp. Hoy es Whapi.cloud.

Es la unica pieza que conoce al proveedor: para cambiarlo, se reescribe este
archivo respetando `leer` y `enviar`, y el resto queda igual.
"""
import asyncio
import logging
from dataclasses import dataclass

import httpx

from agente import config

log = logging.getLogger("agente")
IGNORAR = {"action", "system", "poll", "revoked", "call", "unknown"}
NOMBRES = {"voice": "un audio", "audio": "un audio", "image": "una imagen", "video": "un video",
           "short": "un video", "gif": "un gif", "document": "un documento", "sticker": "un sticker",
           "location": "una ubicación", "live_location": "una ubicación", "contact": "un contacto",
           "contact_list": "contactos"}


@dataclass
class Entrante:
    id: str
    telefono: str
    texto: str
    nombre: str | None = None
    de_persona: bool = False  # lo escribio el dueño desde su telefono


def leer(cuerpo: dict) -> list[Entrante]:
    salida = []
    for m in cuerpo.get("messages") or []:
        chat = str(m.get("chat_id") or "")
        # Solo chats directos. Nunca grupos, estados ni canales.
        # (@lid es un chat directo de alguien que oculta su numero.)
        if not chat.endswith(("@s.whatsapp.net", "@lid")):
            continue
        mio = bool(m.get("from_me"))
        if mio and m.get("source") not in {"mobile", "web"}:
            continue  # eco de lo que mando el propio agente
        tipo = str(m.get("type") or "unknown")
        if tipo in IGNORAR:
            continue
        cont = m.get(tipo) if isinstance(m.get(tipo), dict) else {}
        texto = cont.get("body") or cont.get("caption") or ""
        if tipo == "reply":
            for r in ("buttons_reply", "list_reply"):
                texto = texto or (cont.get(r) or {}).get("title") or ""
        if tipo in NOMBRES:
            texto = f"[Envió {NOMBRES[tipo]}] {texto}".strip()
        if not texto.strip():
            continue
        salida.append(Entrante(id=str(m.get("id") or ""), telefono=chat.removesuffix("@s.whatsapp.net"),
                               texto=texto.strip()[:3000],
                               nombre=None if mio else m.get("from_name"), de_persona=mio))
    return salida


async def enviar(telefono: str, texto: str) -> None:
    async with httpx.AsyncClient(timeout=20) as c:
        for intento in (1, 2):
            try:
                r = await c.post("https://gate.whapi.cloud/messages/text",
                                 headers={"Authorization": f"Bearer {config.WHAPI_TOKEN}"},
                                 json={"to": telefono, "body": texto})
            except httpx.ConnectError:
                # Solo se reintenta si no alcanzo a conectar: asi nunca se manda dos veces.
                if intento == 2:
                    raise
                await asyncio.sleep(2)
                continue
            if r.status_code >= 400:
                log.error("Whapi rechazo el envio (%s): %s", r.status_code, r.text[:300])
            r.raise_for_status()
            return
