"""Decide si una hora se puede tomar y arma el mensaje para el cliente.

El modelo propone; este archivo comprueba. La fecha que ve el cliente la
escribe el codigo, no la IA, para que el dia y la hora sean siempre exactos.
"""
import logging
import time
from datetime import datetime, timedelta

from agente import calendario, config, datos

log = logging.getLogger("agente")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
DIAS_LINDO = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def dia_texto(d: datetime) -> str:
    return f"{DIAS_LINDO[d.weekday()]} {d.day} de {MESES[d.month - 1]}"


def en_palabras(seg: int) -> str:
    d = datetime.fromtimestamp(seg, config.zona())
    return f"{dia_texto(d)} a las {d:%H:%M}"


def _en_horario(ini: datetime, minutos: int) -> bool:
    m = ini.hour * 60 + ini.minute
    return any(a <= m and m + minutos <= b
               for a, b in config.negocio()["horario"][config.DIAS[ini.weekday()]])


async def _ocupados(desde: int, hasta: int, salvo: set[int]) -> tuple[list[tuple[int, int]], bool]:
    propias = await datos.citas(desde=desde, hasta=hasta)
    bloques = [(c.inicio, c.fin) for c in propias if c.id not in salvo]
    ignorar = [(c.inicio, c.fin) for c in propias if c.id in salvo]
    try:
        google = await calendario.ocupado(desde, hasta)
        return bloques + [b for b in google if b not in ignorar], True
    except calendario.SinCalendario:
        return bloques, False


def _choca(ini: int, fin: int, bloques) -> bool:
    return any(ini < b and a < fin for a, b in bloques)


async def alternativas(cerca: int, salvo: set[int] = frozenset(), cuantas: int = 3) -> list[int]:
    a = config.negocio()["agenda"]
    dur = int(a["duracion_minutos"])
    minimo = time.time() + float(a["anticipacion_horas"]) * 3600
    tope = time.time() + int(a["maximo_dias"]) * 86400
    dia = datetime.fromtimestamp(max(cerca if cerca < tope else minimo, minimo), config.zona()).date()
    libres: list[int] = []
    for i in range(8):
        d = dia + timedelta(days=i)
        base = datetime(d.year, d.month, d.day, tzinfo=config.zona())
        bloques, _ = await _ocupados(int(base.timestamp()), int((base + timedelta(days=1)).timestamp()), salvo)
        for ini, fin in config.negocio()["horario"][config.DIAS[d.weekday()]]:
            for m in range(ini, fin - dur + 1, max(30, dur)):
                h = base.replace(hour=m // 60, minute=m % 60)
                s = int(h.timestamp())
                if minimo <= s <= tope and not _choca(s, s + dur * 60, bloques):
                    libres.append(s)
        if len(libres) >= cuantas:
            break
    return sorted(sorted(libres, key=lambda s: abs(s - cerca))[:cuantas])


async def _ofrecer(motivo: str, cerca: int, salvo=frozenset()) -> str:
    horas = await alternativas(cerca, salvo)
    if not horas:
        return f"{motivo} Le pido a {config.negocio()['negocio']['contacto_humano']} que te escriba para coordinar."
    return f"{motivo} Tengo estas horas:\n" + "\n".join(f"• {en_palabras(h)}" for h in horas) + "\n¿Cuál te acomoda?"


async def agendar(telefono: str, d: dict) -> tuple[bool, str]:
    n = config.negocio()
    a, cosa = n["agenda"], n["agenda"]["nombre"]
    dur = int(a["duracion_minutos"])
    try:
        ini = datetime.strptime(f"{d['fecha']} {d['hora']}", "%Y-%m-%d %H:%M").replace(tzinfo=config.zona())
    except (KeyError, ValueError, TypeError):
        return False, "¿Me confirmas el día y la hora que te acomoda?"
    inicio, ahora = int(ini.timestamp()), time.time()
    fin = inicio + dur * 60

    vigentes = await datos.citas(telefono, desde=int(ahora))
    if any(c.inicio == inicio for c in vigentes):
        return True, f"Ya tienes tu {cosa} para el {en_palabras(inicio)}."
    previas = vigentes if d.get("reemplaza") else []
    salvo = {c.id for c in previas}

    if not previas and len(vigentes) >= int(a["maximo_por_cliente"]):
        return False, f"Ya tienes {len(vigentes)} horas tomadas. ¿Quieres cambiar o cancelar alguna?"
    if inicio < ahora + float(a["anticipacion_horas"]) * 3600:
        return False, await _ofrecer("Esa hora ya no alcanzo a tomarla.", inicio, salvo)
    if inicio > ahora + int(a["maximo_dias"]) * 86400:
        return False, await _ofrecer(f"Por ahora agendo hasta {a['maximo_dias']} días hacia adelante.", inicio, salvo)
    if not _en_horario(ini, dur):
        return False, await _ofrecer("A esa hora no atendemos.", inicio, salvo)
    bloques, hay_google = await _ocupados(inicio, fin, salvo)
    if _choca(inicio, fin, bloques):
        return False, await _ofrecer("Esa hora ya está tomada.", inicio, salvo)

    nombre = str(d.get("nombre") or "").strip()
    detalle = str(d.get("detalle") or "").strip()[:500]
    evento, estado = {}, "pendiente"
    if hay_google:
        try:
            evento = await calendario.crear(
                f"{cosa.capitalize()}: {nombre or telefono}",
                f"WhatsApp: +{telefono}\n{detalle}".strip(), inicio, fin)
            estado = "confirmada"
        except calendario.SinCalendario:
            log.exception("No se pudo crear el evento; queda pendiente")
    await datos.crear_cita(telefono=telefono, inicio=inicio, fin=fin, estado=estado, detalle=detalle,
                           evento_id=evento.get("id"), evento_url=evento.get("htmlLink"))
    for c in previas:
        await _anular(c)
    await datos.cambiar(telefono, etapa="agendado")

    saludo = f"Listo, {nombre.split()[0]}." if nombre else "Listo."
    if estado == "confirmada":
        texto = f"{saludo} Tu {cosa} quedó para el {en_palabras(inicio)}."
    else:
        texto = f"{saludo} Anoté tu {cosa} para el {en_palabras(inicio)}. {n['negocio']['contacto_humano']} te confirma por este chat."
    if a["mostrar_detalle"] and detalle:
        texto += f"\n{detalle}\n"
    return True, f"{texto} {a['mensaje_extra']}".replace("\n ", "\n").strip()


async def _anular(c) -> None:
    await datos.cambiar_cita(c.id, estado="cancelada")
    if c.evento_id:
        try:
            await calendario.borrar(c.evento_id)
        except calendario.SinCalendario:
            log.error("La cita %s se cancelo, pero hay que borrarla a mano en Google Calendar", c.id)


async def cancelar(telefono: str) -> str:
    cosa = config.negocio()["agenda"]["nombre"]
    vigentes = await datos.citas(telefono, desde=int(time.time()))
    if not vigentes:
        return f"No encuentro una {cosa} a tu nombre. ¿Me cuentas para qué día era?"
    if len(vigentes) > 1:
        return "Tienes más de una hora tomada. Le aviso a una persona del equipo para que cancele la correcta."
    await _anular(vigentes[0])
    await datos.cambiar(telefono, etapa="en_conversacion")
    return f"Cancelé tu {cosa} del {en_palabras(vigentes[0].inicio)}. ¿Quieres buscar otra hora?"
