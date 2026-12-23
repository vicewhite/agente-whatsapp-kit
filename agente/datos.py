"""Base de datos. PostgreSQL en internet, SQLite solo para probar en tu PC.

La ficha de cada contacto se guarda como JSON: asi cada negocio define sus
propios campos sin modificar tablas (cambiar columnas con la base ya en uso
fue uno de los errores que mas tiempo nos costo).
Las horas se guardan como segundos UTC para no mezclar zonas horarias.
"""
import json
import os
import time
from typing import Optional

from sqlalchemy import BigInteger, Integer, String, Text, delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ETAPAS = {
    "nuevo": "Nuevo",
    "en_conversacion": "En conversación",
    "agendado": "Agendado",
    "necesita_persona": "Necesita persona",
    "cerrado": "Cerrado",
    "descartado": "Descartado",
}


def _url() -> str:
    u = (os.getenv("DATABASE_URL") or "").strip()
    if not u:
        return "sqlite+aiosqlite:///./prueba_local.db"
    for viejo in ("postgres://", "postgresql://"):
        if u.startswith(viejo):
            return "postgresql+asyncpg://" + u[len(viejo):]
    return u


motor = create_async_engine(_url(), pool_pre_ping=True)
Sesion = async_sessionmaker(motor, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Contacto(Base):
    __tablename__ = "contactos"
    telefono: Mapped[str] = mapped_column(String(32), primary_key=True)
    nombre_whatsapp: Mapped[Optional[str]] = mapped_column(String(200))
    etapa: Mapped[str] = mapped_column(String(32), default="nuevo")
    ficha: Mapped[str] = mapped_column(Text, default="{}")
    motivo: Mapped[Optional[str]] = mapped_column(Text)
    pausado_hasta: Mapped[int] = mapped_column(BigInteger, default=0)
    creado: Mapped[int] = mapped_column(BigInteger, default=lambda: int(time.time()))
    actividad: Mapped[int] = mapped_column(BigInteger, default=lambda: int(time.time()))


class Mensaje(Base):
    __tablename__ = "mensajes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telefono: Mapped[str] = mapped_column(String(32), index=True)
    rol: Mapped[str] = mapped_column(String(16))  # cliente | agente | persona
    texto: Mapped[str] = mapped_column(Text)
    creado: Mapped[int] = mapped_column(BigInteger, default=lambda: int(time.time()))


class Cita(Base):
    __tablename__ = "citas"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telefono: Mapped[str] = mapped_column(String(32), index=True)
    inicio: Mapped[int] = mapped_column(BigInteger, index=True)
    fin: Mapped[int] = mapped_column(BigInteger)
    estado: Mapped[str] = mapped_column(String(16))  # confirmada | pendiente | cancelada
    detalle: Mapped[str] = mapped_column(Text, default="")
    evento_id: Mapped[Optional[str]] = mapped_column(Text)
    evento_url: Mapped[Optional[str]] = mapped_column(Text)


class Visto(Base):
    """Mensajes ya recibidos: el proveedor puede avisar dos veces lo mismo."""
    __tablename__ = "mensajes_vistos"
    id: Mapped[str] = mapped_column(String(200), primary_key=True)
    creado: Mapped[int] = mapped_column(BigInteger, default=lambda: int(time.time()))


class Ajuste(Base):
    __tablename__ = "ajustes"
    clave: Mapped[str] = mapped_column(String(64), primary_key=True)
    valor: Mapped[str] = mapped_column(Text)


async def preparar() -> None:
    async with motor.begin() as con:
        await con.run_sync(Base.metadata.create_all)
    async with Sesion() as s:
        await s.execute(delete(Visto).where(Visto.creado < time.time() - 7 * 86400))
        await s.commit()


async def es_nuevo(mensaje_id: str) -> bool:
    if not mensaje_id:
        return True
    async with Sesion() as s:
        s.add(Visto(id=mensaje_id[:200]))
        try:
            await s.commit()
            return True
        except IntegrityError:
            return False


async def contacto(telefono: str, nombre: Optional[str] = None) -> Contacto:
    async with Sesion() as s:
        c = await s.get(Contacto, telefono)
        if c is None:
            c = Contacto(telefono=telefono, nombre_whatsapp=(nombre or None) and nombre[:200],
                         etapa="nuevo", ficha="{}", pausado_hasta=0)
            s.add(c)
            try:
                await s.commit()
            except IntegrityError:
                await s.rollback()
                c = await s.get(Contacto, telefono)
        return c


async def cambiar(telefono: str, **campos) -> None:
    async with Sesion() as s:
        c = await s.get(Contacto, telefono)
        if c:
            for k, v in campos.items():
                setattr(c, k, v)
            await s.commit()


async def sumar_ficha(telefono: str, nuevos: dict) -> None:
    async with Sesion() as s:
        c = await s.get(Contacto, telefono)
        if c and nuevos:
            c.ficha = json.dumps({**json.loads(c.ficha or "{}"), **nuevos}, ensure_ascii=False)
            await s.commit()


async def guardar(telefono: str, rol: str, texto: str) -> None:
    async with Sesion() as s:
        s.add(Mensaje(telefono=telefono, rol=rol, texto=texto))
        c = await s.get(Contacto, telefono)
        if c:
            c.actividad = int(time.time())
        await s.commit()


async def historial(telefono: str, limite: int = 30) -> list[Mensaje]:
    async with Sesion() as s:
        r = await s.scalars(select(Mensaje).where(Mensaje.telefono == telefono)
                            .order_by(Mensaje.id.desc()).limit(limite))
        return list(reversed(r.all()))


async def respuestas_desde(telefono: str, desde: int) -> int:
    async with Sesion() as s:
        return await s.scalar(select(func.count()).select_from(Mensaje).where(
            Mensaje.telefono == telefono, Mensaje.rol == "agente", Mensaje.creado >= desde)) or 0


async def contactos() -> list[Contacto]:
    async with Sesion() as s:
        return list((await s.scalars(select(Contacto).order_by(Contacto.actividad.desc()))).all())


async def borrar_contacto(telefono: str) -> None:
    async with Sesion() as s:
        for tabla in (Mensaje, Cita, Contacto):
            await s.execute(delete(tabla).where(tabla.telefono == telefono))
        await s.commit()


async def citas(telefono: Optional[str] = None, desde: int = 0, hasta: int = 0) -> list[Cita]:
    q = select(Cita).where(Cita.estado != "cancelada").order_by(Cita.inicio)
    if telefono:
        q = q.where(Cita.telefono == telefono)
    if desde:
        q = q.where(Cita.fin > desde)
    if hasta:
        q = q.where(Cita.inicio < hasta)
    async with Sesion() as s:
        return list((await s.scalars(q)).all())


async def crear_cita(**campos) -> Cita:
    async with Sesion() as s:
        c = Cita(**campos)
        s.add(c)
        await s.commit()
        return c


async def cambiar_cita(cita_id: int, **campos) -> None:
    async with Sesion() as s:
        c = await s.get(Cita, cita_id)
        if c:
            for k, v in campos.items():
                setattr(c, k, v)
            await s.commit()


async def ajuste(clave: str) -> Optional[str]:
    async with Sesion() as s:
        a = await s.get(Ajuste, clave)
        return a.valor if a else None


async def poner_ajuste(clave: str, valor: str) -> None:
    async with Sesion() as s:
        await s.merge(Ajuste(clave=clave, valor=valor))
        await s.commit()
