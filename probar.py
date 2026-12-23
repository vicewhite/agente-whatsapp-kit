"""Conversa con tu agente en la terminal, sin WhatsApp.

Usa el mismo codigo que en internet y tu saldo real de Anthropic (centavos).
Necesita solo ANTHROPIC_API_KEY en el archivo .env.
Comandos: "nuevo" parte de cero, "ficha" muestra lo que anoto, "salir" termina.
"""
import asyncio
import json
import logging
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./prueba_local.db"  # nunca toca la base real
from agente import calendario, config, datos, flujo, whatsapp

logging.basicConfig(level=logging.ERROR, format="%(levelname)s %(message)s")
calendario.disponible = lambda: False  # nunca crea eventos reales


async def mostrar(telefono: str, texto: str) -> None:
    print(f"\n{'[Aviso al negocio] ' if telefono == config.negocio()['avisos_whatsapp'] else 'Agente: '}{texto}\n")


async def main() -> None:
    if not config.ANTHROPIC_API_KEY:
        sys.exit("Falta ANTHROPIC_API_KEY en el archivo .env")
    config.negocio()["limites"]["segundos_espera"] = 0
    whatsapp.enviar = mostrar
    await datos.preparar()
    tel = "prueba"
    await datos.borrar_contacto(tel)
    print(f"Conversas con {config.negocio()['agente']['nombre']}. Escribe 'salir' para terminar.\n")
    while True:
        try:
            t = (await asyncio.to_thread(input, "Tú: ")).strip()
        except (EOFError, KeyboardInterrupt):
            break
        if t.lower() == "salir":
            break
        if t.lower() == "nuevo":
            await datos.borrar_contacto(tel)
            print("--- Conversación nueva ---")
            continue
        if t.lower() == "ficha":
            await asyncio.gather(*flujo._tareas)
            c = await datos.contacto(tel)
            print(json.dumps(json.loads(c.ficha), ensure_ascii=False, indent=2), "| etapa:", c.etapa)
            continue
        if not t:
            continue
        # En la prueba no dejamos que la pausa por derivar corte la conversacion.
        await datos.cambiar(tel, pausado_hasta=0)
        await flujo.recibir(whatsapp.Entrante(id="", telefono=tel, texto=t, nombre=None))
    await asyncio.gather(*flujo._tareas)


try:
    asyncio.run(main())
except config.ErrorConfig as e:
    sys.exit(f"FALTA CORREGIR: {e}")
