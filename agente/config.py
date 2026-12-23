"""Lee negocio.yaml, la carpeta conocimiento/ y las variables de entorno.

Todo lo que cambia de un negocio a otro vive en esos archivos. El codigo es
el mismo para una clinica, un taller o una corredora de propiedades.
"""
import csv
import hashlib
import hmac
import io
import os
import re
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

DIAS = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
MAX_CONOCIMIENTO = 120_000  # caracteres; mas que esto encarece cada respuesta


class ErrorConfig(Exception):
    """Algo falta o esta mal escrito. El mensaje se muestra tal cual."""


def _leer_texto(ruta: Path) -> str:
    # Excel en español suele guardar los CSV en Windows-1252, no en UTF-8.
    crudo = ruta.read_bytes()
    try:
        return crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        return crudo.decode("cp1252", errors="replace")


def _csv_a_texto(ruta: Path) -> str:
    texto = _leer_texto(ruta)
    primera = texto.split("\n", 1)[0]
    separador = max([";", ",", "\t"], key=primera.count)
    lineas = []
    for fila in csv.DictReader(io.StringIO(texto), delimiter=separador):
        datos = {(k or "").strip(): (v or "").strip()
                 for k, v in fila.items() if isinstance(v, str)}
        # Una columna "disponible" en "no" saca la fila sin tener que borrarla.
        if datos.get("disponible", "si").lower() in {"no", "0", "false", "vendido", "arrendado"}:
            continue
        partes = [f"{k}: {v}" for k, v in datos.items() if k and v]
        if partes:
            lineas.append("- " + " | ".join(partes))
    return "\n".join(lineas)


def cargar_conocimiento(carpeta: Path) -> str:
    bloques = []
    for ruta in sorted(carpeta.glob("*")):
        if ruta.name.startswith((".", "~")) or ruta.name.upper() == "LEEME.MD":
            continue
        if ruta.suffix.lower() == ".csv":
            cuerpo = _csv_a_texto(ruta)
        elif ruta.suffix.lower() in {".md", ".txt"}:
            cuerpo = _leer_texto(ruta)
        else:
            continue
        if cuerpo.strip():
            bloques.append(f"## {ruta.stem}\n{cuerpo.strip()}")
    return "\n\n".join(bloques)


def cargar_negocio(ruta: Path) -> dict:
    if not ruta.exists():
        raise ErrorConfig(
            "Falta negocio.yaml. Crealo con /agente-whatsapp o "
            "/agente-whatsapp-corredores en Claude Code.")
    try:
        n = yaml.safe_load(_leer_texto(ruta)) or {}
    except yaml.YAMLError as e:
        raise ErrorConfig(f"negocio.yaml esta mal escrito: {e}")
    return validar(n)


def _rango(texto: str) -> tuple[int, int]:
    m = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})\s*", str(texto))
    if not m:
        raise ErrorConfig(f'Horario mal escrito: "{texto}". Usa el formato "09:00-18:00".')
    a, b, c, d = map(int, m.groups())
    ini, fin = a * 60 + b, c * 60 + d
    if not (0 <= ini < fin <= 24 * 60) or b > 59 or d > 59:
        raise ErrorConfig(f'Horario imposible: "{texto}".')
    return ini, fin


def validar(n: dict) -> dict:
    faltan = [f"{grupo}.{campo}" for grupo, campos in {
        "agente": ["nombre", "tono"],
        "negocio": ["nombre", "rubro", "descripcion", "contacto_humano"],
    }.items() for campo in campos if not str((n.get(grupo) or {}).get(campo) or "").strip()]
    if faltan:
        raise ErrorConfig("Faltan datos en negocio.yaml: " + ", ".join(faltan))
    if "[COMPLETAR" in yaml.safe_dump(n, allow_unicode=True).upper():
        raise ErrorConfig("Quedan datos marcados como [COMPLETAR] en negocio.yaml.")

    n.setdefault("zona_horaria", "America/Santiago")
    try:
        ZoneInfo(n["zona_horaria"])
    except Exception:
        raise ErrorConfig(f'Zona horaria desconocida: {n["zona_horaria"]}')

    horario = n.get("horario") or {}
    sobran = set(horario) - set(DIAS)
    if sobran:
        raise ErrorConfig(f"Dias mal escritos en horario (van sin tilde): {', '.join(map(str, sobran))}")
    n["horario"] = {d: [_rango(r) for r in (horario.get(d) or [])] for d in DIAS}

    a = n["agenda"] = {"activa": False, "nombre": "cita", "duracion_minutos": 60,
                       "anticipacion_horas": 2, "maximo_dias": 30,
                       "mensaje_extra": "", "mostrar_detalle": False, "maximo_por_cliente": 3, **(n.get("agenda") or {})}
    if a["activa"] and not any(n["horario"].values()):
        raise ErrorConfig("La agenda esta activa, pero el horario esta vacio.")
    if a["activa"] and not 5 <= int(a["duracion_minutos"]) <= 480:
        raise ErrorConfig("agenda.duracion_minutos debe estar entre 5 y 480.")

    claves = set()
    n["ficha"] = n.get("ficha") or []
    for c in n["ficha"]:
        clave = str(c.get("clave", ""))
        if not re.fullmatch(r"[a-z][a-z0-9_]*", clave):
            raise ErrorConfig(f'Clave de ficha invalida: "{clave}". Usa minusculas, numeros y guion bajo.')
        if clave in claves:
            raise ErrorConfig(f"La clave de ficha {clave} esta repetida.")
        claves.add(clave)
        c.setdefault("etiqueta", clave.replace("_", " ").capitalize())
    if "nombre" not in claves:
        n["ficha"].insert(0, {"clave": "nombre", "etiqueta": "Nombre",
                              "pregunta": "nombre del cliente", "obligatoria": True})

    n["limites"] = {"respuestas_por_dia": 60, "pausa_horas": 12, "segundos_espera": 4,
                    **(n.get("limites") or {})}
    n["reglas"] = n.get("reglas") or []
    n["derivar_cuando"] = n.get("derivar_cuando") or []
    n["ignorar_numeros"] = [solo_digitos(x) for x in (n.get("ignorar_numeros") or [])]
    n["avisos_whatsapp"] = solo_digitos(n.get("avisos_whatsapp") or "")
    return n


def solo_digitos(x) -> str:
    return re.sub(r"\D", "", str(x))


def _env(nombre: str, defecto: str = "") -> str:
    # Los espacios y saltos de linea al pegar una clave son un error clasico.
    return (os.getenv(nombre) or defecto).strip()


EN_RENDER = bool(_env("RENDER"))
ANTHROPIC_API_KEY = _env("ANTHROPIC_API_KEY")
WHAPI_TOKEN = _env("WHAPI_TOKEN")
PANEL_CLAVE = _env("PANEL_CLAVE")
CLAVE_SESION = _env("CLAVE_SESION")
GOOGLE_CLIENT_ID = _env("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = _env("GOOGLE_CLIENT_SECRET")
URL_PUBLICA = (_env("URL_PUBLICA") or _env("RENDER_EXTERNAL_URL") or "http://localhost:8000").rstrip("/")
MODELO = _env("MODELO", "claude-sonnet-5-6")
ESFUERZO = os.getenv("ESFUERZO", "low").strip()  # cuanto piensa antes de contestar; vacio = no enviarlo
MODELO_FICHA = _env("MODELO_FICHA", "claude-haiku-5-5")


def revisar_entorno() -> None:
    """Corre al encender el servidor. Mejor no partir que partir abierto."""
    faltan = [k for k, v in {"ANTHROPIC_API_KEY": ANTHROPIC_API_KEY, "WHAPI_TOKEN": WHAPI_TOKEN,
                             "PANEL_CLAVE": PANEL_CLAVE, "CLAVE_SESION": CLAVE_SESION}.items() if not v]
    if faltan:
        raise ErrorConfig("Faltan variables de entorno: " + ", ".join(faltan))
    if len(PANEL_CLAVE) < 10:
        raise ErrorConfig("PANEL_CLAVE es muy corta: usa 10 caracteres o mas.")
    if len(CLAVE_SESION) < 24:
        raise ErrorConfig("CLAVE_SESION es muy corta: usa 24 caracteres o mas.")
    if EN_RENDER and not _env("DATABASE_URL"):
        raise ErrorConfig(
            "Falta DATABASE_URL. Sin PostgreSQL, Render borra las conversaciones en cada publicacion.")


def token_webhook() -> str:
    """Parte secreta de la direccion del webhook. Sin ella, cualquiera que
    conozca tu servidor podria gastar tu saldo de IA o hacer que el agente
    escriba a numeros ajenos."""
    return hmac.new(CLAVE_SESION.encode(), b"webhook", hashlib.sha256).hexdigest()[:40]


_negocio = None
_conocimiento = None


def negocio() -> dict:
    global _negocio
    if _negocio is None:
        _negocio = cargar_negocio(RAIZ / "negocio.yaml")
    return _negocio


def conocimiento() -> str:
    global _conocimiento
    if _conocimiento is None:
        _conocimiento = cargar_conocimiento(RAIZ / "conocimiento")
        if len(_conocimiento) > MAX_CONOCIMIENTO:
            raise ErrorConfig(
                f"La carpeta conocimiento/ tiene {len(_conocimiento):,} caracteres y el maximo es "
                f"{MAX_CONOCIMIENTO:,}. Deja solo lo que el agente necesita para responder.")
        if "FILA DE EJEMPLO" in _conocimiento or "[COMPLETAR" in _conocimiento:
            raise ErrorConfig("En conocimiento/ quedan datos de ejemplo o marcados como [COMPLETAR].")
    return _conocimiento


def zona() -> ZoneInfo:
    return ZoneInfo(negocio()["zona_horaria"])
