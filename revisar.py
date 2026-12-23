"""Revisa la configuracion sin gastar nada ni conectarse a internet.

  python revisar.py           revisa negocio.yaml y conocimiento/
  python revisar.py --clave   genera un texto al azar para CLAVE_SESION
"""
import secrets
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

if "--clave" in sys.argv:
    print(secrets.token_urlsafe(36))
    sys.exit()

from agente import agenda, cerebro, config

try:
    n = config.negocio()
    con = config.conocimiento()
    texto = cerebro.instrucciones()
except config.ErrorConfig as e:
    sys.exit(f"FALTA CORREGIR: {e}")

print(f"Negocio:       {n['negocio']['nombre']} ({n['negocio']['rubro']})")
print(f"Agente:        {n['agente']['nombre']}")
print(f"Ficha:         {', '.join(c['etiqueta'] for c in n['ficha'])}")
for i, d in enumerate(config.DIAS):
    print(f"{agenda.DIAS_LINDO[i]:<14} " + (", ".join(f"{a//60:02d}:{a%60:02d}-{b//60:02d}:{b%60:02d}" for a, b in n['horario'][d]) or "cerrado"))
print(f"Agenda:        {'si, ' + n['agenda']['nombre'] + ' de ' + str(n['agenda']['duracion_minutos']) + ' min' if n['agenda']['activa'] else 'no'}")
print(f"Conocimiento:  {len(con):,} caracteres")
print(f"Instrucciones: unos {len(texto)//3:,} tokens por respuesta")
if not con:
    print("AVISO: conocimiento/ esta vacia. El agente no podra dar precios ni detalles.")
if not n["avisos_whatsapp"]:
    print("AVISO: no hay avisos_whatsapp. Cuando alguien pida una persona, solo lo veras en el panel.")
if len(texto) > 60_000:
    print("AVISO: es mucha informacion y cada respuesta costara mas. Deja solo lo necesario.")
print("\nTODO BIEN: la configuracion esta completa.")
