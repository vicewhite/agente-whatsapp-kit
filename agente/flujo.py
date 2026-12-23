"""Lo que pasa desde que llega un mensaje hasta que se responde."""
import asyncio
import logging
import time
from collections import defaultdict

from agente import agenda, cerebro, config, datos, whatsapp

log = logging.getLogger("agente")
_turno: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)  # un mensaje a la vez por cliente
_entrada: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)  # se guardan en el orden en que llegan
_agenda = asyncio.Lock()  # dos clientes no pueden tomar la misma hora a la vez
_ultimo: dict[str, int] = {}
_tareas: set[asyncio.Task] = set()


def lanzar(coro) -> None:
    t = asyncio.create_task(coro)
    _tareas.add(t)
    t.add_done_callback(_tareas.discard)


async def recibir(m: whatsapp.Entrante) -> None:
    try:
        await _recibir(m)
    except Exception:
        log.exception("Fallo atendiendo a %s", m.telefono)


async def _recibir(m: whatsapp.Entrante) -> None:
    n = config.negocio()
    if m.telefono in n["ignorar_numeros"] or m.telefono == n["avisos_whatsapp"]:
        return
    async with _entrada[m.telefono]:
        if not await datos.es_nuevo(m.id):
            return
        c = await datos.contacto(m.telefono, m.nombre)

        if m.de_persona:
            # Alguien del negocio tomo la conversacion desde su telefono: el agente se calla.
            await datos.guardar(m.telefono, "persona", m.texto)
            await datos.cambiar(m.telefono, pausado_hasta=max(
                c.pausado_hasta, int(time.time() + float(n["limites"]["pausa_horas"]) * 3600)))
            return

        await datos.guardar(m.telefono, "cliente", m.texto)
        # La gente escribe en varios mensajes seguidos. Se espera un poco y se
        # responde una sola vez, al ultimo.
        marca = _ultimo[m.telefono] = _ultimo.get(m.telefono, 0) + 1
    await asyncio.sleep(float(n["limites"]["segundos_espera"]))
    if _ultimo.get(m.telefono) != marca:
        return
    async with _turno[m.telefono]:
        if _ultimo.get(m.telefono) != marca:
            return
        await responder(m.telefono)


async def _decir(telefono: str, texto: str) -> None:
    # Primero se envia y despues se guarda: el panel muestra solo lo que salio.
    await whatsapp.enviar(telefono, texto)
    await datos.guardar(telefono, "agente", texto)


async def _derivar(telefono: str, motivo: str) -> None:
    n = config.negocio()
    await datos.cambiar(telefono, etapa="necesita_persona", motivo=motivo[:300],
                        pausado_hasta=int(time.time() + float(n["limites"]["pausa_horas"]) * 3600))
    await _avisar(f"Un cliente necesita que le escribas: +{telefono}\nMotivo: {motivo[:300]}")


async def _avisar(texto: str) -> None:
    destino = config.negocio()["avisos_whatsapp"]
    if destino:
        try:
            await whatsapp.enviar(destino, texto)
        except Exception:
            log.exception("No se pudo avisar al negocio")


async def responder(telefono: str) -> None:
    n = config.negocio()
    c = await datos.contacto(telefono)
    if c.pausado_hasta > time.time():
        return
    persona = n["negocio"]["contacto_humano"]

    # Tope diario: corta conversaciones infinitas (otro bot, alguien jugando) y protege tu saldo.
    if await datos.respuestas_desde(telefono, int(time.time()) - 86400) >= int(n["limites"]["respuestas_por_dia"]):
        await _derivar(telefono, "Llegó al tope de respuestas del día")
        await _decir(telefono, f"Para seguir ayudándote mejor, {persona} te va a escribir por este chat.")
        return

    try:
        texto, orden, d = await cerebro.pensar(telefono)
    except Exception:
        log.exception("La IA no respondio")
        await _derivar(telefono, "La IA no respondió (revisa el saldo y los registros)")
        await _decir(telefono, f"Tuve un problema técnico. {persona} te escribe a la brevedad.")
        return

    if orden in {"AGENDAR", "CANCELAR"} and n["agenda"]["activa"]:
        async with _agenda:
            if orden == "AGENDAR":
                ok, texto = await agenda.agendar(telefono, d)
                if ok:
                    await _avisar(f"Nueva {n['agenda']['nombre']} de +{telefono}: {texto}")
            else:
                texto = await agenda.cancelar(telefono)
                await _avisar(f"Cancelación de +{telefono}: {texto}")
                if "Le aviso a una persona" in texto:
                    orden, d = "DERIVAR", {"motivo": "Quiere cancelar y tiene más de una hora tomada"}
    if orden == "DERIVAR":
        await _derivar(telefono, str(d.get("motivo") or "Pidió hablar con una persona"))
        texto = texto or f"{persona} te va a escribir por este chat."
    texto = texto or "¿Me lo puedes contar con otras palabras?"

    if c.etapa == "nuevo" and orden is None:
        await datos.cambiar(telefono, etapa="en_conversacion")
    await _decir(telefono, texto)
    lanzar(cerebro.anotar_ficha(telefono))
