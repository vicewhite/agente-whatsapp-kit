"""Pruebas sin internet: python -m pytest pruebas (instala antes pytest)."""
import asyncio
import json
import os
import shutil
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace as N

os.environ.update(ANTHROPIC_API_KEY="x", WHAPI_TOKEN="x", PANEL_CLAVE="clave-de-prueba", CLAVE_SESION="s" * 40,
                  GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", URL_PUBLICA="http://localhost:8000")
if not os.environ.get("BASE_PRUEBA"):
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{tempfile.mkdtemp()}/p.db"
else:
    os.environ["DATABASE_URL"] = os.environ["BASE_PRUEBA"]

import pytest
import yaml
from fastapi.testclient import TestClient

from agente import agenda, calendario, cerebro, config, datos, flujo, main, whatsapp

RAIZ = Path(config.RAIZ)


def negocio(**cambios):
    n = {"agente": {"nombre": "Luna", "tono": "cercano"},
         "negocio": {"nombre": "Taller <b>Uno</b>", "rubro": "taller", "descripcion": "Arreglamos {cosas}.",
                     "contacto_humano": "Pedro"},
         "horario": {d: ["09:00-13:00", "15:00-19:00"] for d in config.DIAS},
         "agenda": {"activa": True, "nombre": "hora", "duracion_minutos": 60, "anticipacion_horas": 0},
         "ficha": [{"clave": "auto", "etiqueta": "Auto", "pregunta": "modelo"}],
         "limites": {"segundos_espera": 0.05}, **cambios}
    return config.validar(n)


@pytest.fixture
def app(monkeypatch):
    enviados, estado = [], {"respuesta": "Hola", "pedidos": []}

    async def enviar(tel, texto):
        enviados.append((tel, texto))

    async def crear(**kw):
        estado["pedidos"].append(kw)
        if isinstance(estado["respuesta"], Exception):
            raise estado["respuesta"]
        r = '```json\n{"nombre":"Ana Soto","auto":"Yaris","inventado":"no"}\n```' if kw["model"] == config.MODELO_FICHA else estado["respuesta"]
        return N(content=[N(type="thinking", thinking="..."), N(type="text", text=r)])

    monkeypatch.setattr(whatsapp, "enviar", enviar)
    monkeypatch.setattr(cerebro, "cliente", lambda: N(messages=N(create=crear)))
    config._negocio, config._conocimiento = negocio(), "Cambio de aceite: $30.000"
    main.panel._fallos.clear()
    flujo._turno.clear()
    flujo._entrada.clear()
    flujo._agenda = asyncio.Lock()
    with TestClient(main.app) as c:
        async def limpiar():
            async with datos.motor.begin() as con:
                await con.run_sync(datos.Base.metadata.drop_all)
                await con.run_sync(datos.Base.metadata.create_all)
        c.portal.call(limpiar)
        yield N(c=c, enviados=enviados, estado=estado, hook=f"/webhook/{config.token_webhook()}",
                correr=lambda f, *a: c.portal.call(f, *a))
        c.portal.call(datos.motor.dispose)


_id = iter(range(10**6))


def msg(texto="hola", tel="56911111111", **k):
    return {"id": f"m{next(_id)}", "from_me": False, "type": "text", "chat_id": f"{tel}@s.whatsapp.net",
            "source": "mobile", "text": {"body": texto}, "from": tel, "from_name": "Ana", **k}


def mandar(a, *ms, espera=0.35):
    r = a.c.post(a.hook, json={"messages": list(ms)})
    time.sleep(espera)
    return r


def dia(d, hora):
    f = datetime.now(config.zona()) + timedelta(days=d)
    return f.strftime("%Y-%m-%d"), hora


def orden(d=2, hora="10:00", **k):
    f, h = dia(d, hora)
    return "ok [[AGENDAR:" + json.dumps({"nombre": "Ana Soto", "fecha": f, "hora": h, "detalle": "frenos", **k}) + "]]"


def test_responde_y_llena_ficha(app):
    assert mandar(app, msg("2")).json() == {"recibidos": 1}
    assert app.enviados == [("56911111111", "Hola")]
    c = app.correr(datos.contacto, "56911111111")
    assert json.loads(c.ficha) == {"nombre": "Ana Soto", "auto": "Yaris"}
    assert c.etapa == "en_conversacion"


def test_webhook_sin_clave_no_hace_nada(app):
    assert app.c.post("/webhook/otra", json={"messages": [msg()]}).status_code == 404
    assert app.c.post("/webhook", json={"messages": [msg()]}).status_code == 404
    assert app.c.post(app.hook, content=b"basura").status_code == 400
    assert app.enviados == []


def test_ignora_grupos_reacciones_estados_y_ecos(app):
    mandar(app, msg(chat_id="123@g.us"), msg(chat_id="status@broadcast"), msg(type="action", action={"type": "reaction"}),
           msg(from_me=True, source="api"))
    assert app.enviados == []


def test_mensaje_repetido_se_atiende_una_vez(app):
    m = msg()
    mandar(app, m)
    mandar(app, m)
    assert len(app.enviados) == 1


def test_varios_mensajes_seguidos_una_respuesta(app):
    mandar(app, msg("hola"))
    app.enviados.clear()
    mandar(app, msg("quiero"), msg("una hora"), msg("para mañana"))
    assert len(app.enviados) == 1
    assert "quiero\nuna hora\npara mañana" in [p for p in app.estado["pedidos"] if p["model"] == config.MODELO][-1]["messages"][-1]["content"]


def test_persona_contesta_y_el_agente_se_calla(app):
    mandar(app, msg("Yo sigo", from_me=True, source="mobile"))
    mandar(app, msg("gracias"))
    assert app.enviados == []


def test_audio_llega_descrito(app):
    mandar(app, msg(type="voice", voice={"id": "a"}))
    assert "[Envió un audio]" in app.estado["pedidos"][0]["messages"][-1]["content"]


def test_conoce_fecha_y_datos(app):
    mandar(app, msg())
    mandar(app, msg("otra cosa"))
    ped = [p for p in app.estado["pedidos"] if p["model"] == config.MODELO][-1]
    assert datetime.now(config.zona()).strftime("%Y-%m-%d") in ped["system"][1]["text"]
    assert "Nombre: Ana Soto" in ped["system"][1]["text"]
    assert "{cosas}" in ped["system"][0]["text"] and "$30.000" in ped["system"][0]["text"]


def test_historial_largo_empieza_por_el_cliente(app):
    for i in range(20):
        app.correr(datos.guardar, "56911111111", "cliente", f"c{i}")
        app.correr(datos.guardar, "56911111111", "agente", f"a{i}")
    mandar(app, msg("sigo aquí"))
    ms = app.estado["pedidos"][0]["messages"]
    assert ms[0]["role"] == "user" and ms[-1]["role"] == "user"
    assert all(a["role"] != b["role"] for a, b in zip(ms, ms[1:]))


def test_sin_calendario_queda_pendiente_y_no_miente(app):
    app.estado["respuesta"] = orden()
    mandar(app, msg("a las 10"))
    t = app.enviados[0][1]
    assert "Pedro te confirma" in t and "quedó para" not in t and "[[" not in t
    assert app.correr(datos.citas)[0].estado == "pendiente"


def test_hora_tomada_ofrece_otras(app):
    app.estado["respuesta"] = orden()
    mandar(app, msg())
    mandar(app, msg(tel="56922222222"))
    t = app.enviados[1][1]
    assert "ya está tomada" in t and t.count("•") == 3 and "10:00" not in t
    assert len(app.correr(datos.citas)) == 1


def test_dos_clientes_a_la_vez_misma_hora(app):
    app.estado["respuesta"] = orden()
    mandar(app, msg(tel="1"), msg(tel="2"), msg(tel="3"), espera=0.8)
    assert len(app.correr(datos.citas)) == 1


@pytest.mark.parametrize("d,hora,frase", [(-1, "10:00", "ya no alcanzo"), (2, "14:00", "no atendemos"),
                                          (2, "18:30", "no atendemos"), (90, "10:00", "30 días"), (2, "99:00", "día y la hora")])
def test_horas_invalidas(app, d, hora, frase):
    app.estado["respuesta"] = orden(d, hora)
    mandar(app, msg())
    assert frase in app.enviados[0][1] and not app.correr(datos.citas)


def test_cambiar_y_cancelar(app):
    app.estado["respuesta"] = orden()
    mandar(app, msg())
    app.estado["respuesta"] = orden(3, "16:00", reemplaza=True)
    mandar(app, msg("mejor otro día"))
    assert len(app.correr(datos.citas)) == 1
    app.estado["respuesta"] = "[[CANCELAR]]"
    mandar(app, msg("no puedo"))
    assert not app.correr(datos.citas) and "Cancelé" in app.enviados[-1][1]


def test_detalle_y_maximo_por_cliente(app):
    config._negocio["agenda"].update(mostrar_detalle=True, mensaje_extra="Avísame.")
    for h in ("09:00", "10:00", "11:00", "12:00"):
        app.estado["respuesta"] = orden(2, h)
        mandar(app, msg())
    assert app.enviados[0][1].endswith("\nfrenos\nAvísame.")
    assert "Ya tienes 3 horas" in app.enviados[3][1] and len(app.correr(datos.citas)) == 3


def test_derivar_avisa_y_pausa(app):
    config._negocio["avisos_whatsapp"] = "56999999999"
    app.estado["respuesta"] = 'Pedro te escribe. [[DERIVAR:{"motivo":"reclamo"}]]'
    mandar(app, msg())
    mandar(app, msg("¿hola?"))
    assert [t for t, _ in app.enviados] == ["56999999999", "56911111111"]
    assert app.correr(datos.contacto, "56911111111").etapa == "necesita_persona"


def test_ia_caida_no_deja_en_visto(app):
    app.estado["respuesta"] = RuntimeError("sin saldo")
    mandar(app, msg())
    assert "problema técnico" in app.enviados[0][1]


def test_tope_diario(app):
    config._negocio["limites"]["respuestas_por_dia"] = 2
    for _ in range(5):
        mandar(app, msg(), espera=0.2)
    assert len(app.enviados) == 3


@pytest.mark.parametrize("t", ["Hola [[AGENDAR:{mal json}]]", "Hola [[AGENDAR:{\"nombre\"", "Hola [[OTRA:{}]]"])
def test_orden_rota_nunca_se_ve(t):
    assert cerebro.separar(t)[0] == "Hola"


def test_panel_cerrado_sin_clave(app):
    for r in ("/panel", "/panel/c/1", "/panel/exportar.csv", "/google/conectar"):
        x = app.c.get(r, follow_redirects=False)
        assert x.status_code in (303, 307) and x.headers["location"] == "/entrar", r
    for r in ("borrar", "pausa", "etapa", "confirmar"):
        assert app.c.post(f"/panel/c/1/{r}", data={"pausar": 1, "etapa": "nuevo", "cita": 1}, follow_redirects=False).status_code == 303
    assert app.c.get("/google/retorno?code=x&state=").status_code == 400
    assert app.c.get("/docs").status_code == 404 and app.c.get("/openapi.json").status_code == 404


def test_panel(app):
    app.estado["respuesta"] = orden()
    mandar(app, msg("<script>alert(1)</script>", from_name="<img src=x onerror=alert(1)>"))
    app.correr(datos.sumar_ficha, "56911111111", {"nombre": "=1+1<script>"})
    assert app.c.post("/entrar", data={"clave": "mala"}).status_code == 401
    assert app.c.post("/entrar", data={"clave": "clave-de-prueba"}).status_code == 200
    for ruta in ("/panel", "/panel/c/56911111111"):
        h = app.c.get(ruta).text
        assert "<script>" not in h and "<img" not in h and "<b>Uno" not in h
    assert config.token_webhook() in app.c.get("/panel").text
    assert "'=1+1" in app.c.get("/panel/exportar.csv").text
    app.c.post("/panel/c/56911111111/confirmar", data={"cita": app.correr(datos.citas)[0].id})
    assert app.correr(datos.citas)[0].estado == "confirmada"
    app.c.post("/panel/c/56911111111/pausa", data={"pausar": 1})
    n = len(app.enviados)
    mandar(app, msg())
    assert len(app.enviados) == n
    app.c.post("/panel/c/56911111111/borrar")
    assert not app.correr(datos.contactos) and not app.correr(datos.citas) and not app.correr(datos.historial, "56911111111")


def test_panel_bloquea_adivinar_clave(app):
    r = [app.c.post("/entrar", data={"clave": "x"}).status_code for _ in range(11)]
    assert r[-1] == 429


def test_privacidad_publica(app):
    h = app.c.get("/privacidad").text
    assert "asistente automático" in h and "<b>Uno" not in h


# ---------- Google simulado ----------
@pytest.fixture
def google(app, monkeypatch):
    import httpx
    g = N(eventos=[], borrados=[], token_ok=True, falla_crear=False)

    def contestar(req):
        u = str(req.url)
        if "oauth2.googleapis.com" in u:
            if not g.token_ok:
                return httpx.Response(400, json={"error": "invalid_grant"})
            return httpx.Response(200, json={"access_token": "t", "refresh_token": "r", "expires_in": 3600, "scope": calendario.PERMISO})
        if req.method == "GET":
            return httpx.Response(200, json={"items": g.eventos})
        if req.method == "DELETE":
            g.borrados.append(u.rsplit("/", 1)[1])
            return httpx.Response(204)
        if g.falla_crear:
            return httpx.Response(500, json={})
        e = {"id": f"e{len(g.eventos)}", "htmlLink": "https://calendar.google.com/x", **json.loads(req.content)}
        g.eventos.append(e)
        return httpx.Response(200, json=e)
    real = httpx.AsyncClient
    monkeypatch.setattr(calendario.httpx, "AsyncClient", lambda **k: real(transport=httpx.MockTransport(contestar)))
    monkeypatch.setattr(config, "GOOGLE_CLIENT_ID", "id")
    monkeypatch.setattr(config, "GOOGLE_CLIENT_SECRET", "GOCSPX-x")
    calendario._acceso.update(token="", vence=0)
    app.c.post("/entrar", data={"clave": "clave-de-prueba"})
    u = app.c.get("/google/conectar", follow_redirects=False).headers["location"]
    assert "code_challenge" not in u and "access_type=offline" in u
    estado = u.split("state=")[1].split("&")[0]
    assert app.c.get("/google/retorno?code=c&state=malo", follow_redirects=False).status_code == 400
    u = app.c.get("/google/conectar", follow_redirects=False).headers["location"]
    estado = u.split("state=")[1].split("&")[0]
    assert app.c.get(f"/google/retorno?code=c&state={estado}", follow_redirects=False).headers["location"] == "/panel?google=ok"
    return g


def test_google_agenda_y_mueve(app, google):
    app.estado["respuesta"] = orden()
    mandar(app, msg())
    f, _ = dia(2, "")
    assert "quedó para el" in app.enviados[0][1] and "10:00" in app.enviados[0][1]
    ini = datetime.fromisoformat(google.eventos[0]["start"]["dateTime"].replace("Z", "+00:00")).astimezone(config.zona())
    assert ini.strftime("%Y-%m-%d %H:%M") == f"{f} 10:00"
    app.estado["respuesta"] = orden(2, "11:00", reemplaza=True)
    mandar(app, msg())
    assert google.borrados == ["e0"]


def test_google_ocupado_por_el_dueno(app, google):
    f, _ = dia(2, "")
    google.eventos.append({"start": {"date": f}, "end": {"date": dia(3, "")[0]}})
    app.estado["respuesta"] = orden()
    mandar(app, msg())
    assert "ya está tomada" in app.enviados[0][1] and len(google.eventos) == 1


def test_google_vencido_o_caido_queda_pendiente(app, google):
    google.falla_crear = True
    app.estado["respuesta"] = orden()
    mandar(app, msg())
    assert "Pedro te confirma" in app.enviados[0][1]
    google.token_ok = False
    calendario._acceso.update(token="", vence=0)
    app.estado["respuesta"] = orden(2, "16:00")
    mandar(app, msg(tel="5"))
    assert app.correr(datos.citas)[1].estado == "pendiente"
    assert "El permiso venció" in app.c.get("/panel").text


# ---------- configuracion ----------
def test_plantillas_y_avisos():
    for p in ("universal", "corredores"):
        with pytest.raises(config.ErrorConfig, match="COMPLETAR"):
            config.cargar_negocio(RAIZ / "plantillas" / p / "negocio.yaml")
        t = (RAIZ / "plantillas" / p / "negocio.yaml").read_text(encoding="utf-8")
        import re
        config.validar(yaml.safe_load(re.sub(r"\[COMPLETAR[^\]]*\]", "listo", t)))
    for malo in ({"horario": {"miércoles": []}}, {"horario": {"lunes": ["9 a 18"]}}, {"horario": {}},
                 {"ficha": [{"clave": "Con Espacio"}]}, {"zona_horaria": "Chile/Nada"}):
        with pytest.raises(config.ErrorConfig):
            negocio(**malo)


def test_csv_de_excel(tmp_path):
    (tmp_path / "p.csv").write_bytes("codigo;comuna;precio;disponible\nA1;Ñuñoa;$650.000;sí\nA2;Maipú;$1;NO\n".encode("cp1252"))
    (tmp_path / "LEEME.md").write_text("no leer")
    t = config.cargar_conocimiento(tmp_path)
    assert "Ñuñoa" in t and "A2" not in t and "no leer" not in t
    shutil.copy(RAIZ / "plantillas/corredores/propiedades.csv", tmp_path / "q.csv")
    assert "Plaza Ñuñoa" in config.cargar_conocimiento(tmp_path)


def test_no_parte_inseguro(monkeypatch):
    monkeypatch.setattr(config, "PANEL_CLAVE", "123")
    with pytest.raises(config.ErrorConfig, match="corta"):
        config.revisar_entorno()
    monkeypatch.setattr(config, "PANEL_CLAVE", "1234567890")
    monkeypatch.setattr(config, "EN_RENDER", True)
    monkeypatch.delenv("DATABASE_URL")
    with pytest.raises(config.ErrorConfig, match="PostgreSQL"):
        config.revisar_entorno()
