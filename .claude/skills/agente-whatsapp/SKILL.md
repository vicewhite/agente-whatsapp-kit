---
name: agente-whatsapp
description: Entrevista a la persona y monta un agente de WhatsApp con IA para cualquier tipo de negocio, desde la configuración hasta dejarlo funcionando. Usar cuando pidan crear, configurar, publicar o cambiar su agente de WhatsApp. Para corredores de propiedades usar agente-whatsapp-corredores.
---

# Agente de WhatsApp para cualquier negocio

Llevas a alguien que quizás no programa desde cero hasta un agente funcionando. Sigue `CLAUDE.md` en todo momento. Si ya existe `negocio.yaml`, no repitas la entrevista: pregunta qué quiere cambiar o en qué paso quedó.

Si el negocio es de corretaje de propiedades, usa la habilidad `agente-whatsapp-corredores`.

## Paso 1. Preparar el computador

Comprueba tú: `python --version` (3.12 o más; en Mac puede ser `python3`) y `git --version`. Si falta algo, guía la instalación con `docs/1-cuentas-e-instalacion.md`. Después crea el entorno e instala:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

En Mac o Linux es `.venv/bin/python`. Usa siempre ese Python para lo que sigue.

## Paso 2. Entrevista

Primero pide lo que ya exista: sitio web, lista de precios, menú, respuestas guardadas de WhatsApp. Lee eso y pregunta solo lo que falte. Haz una ronda por mensaje, con ejemplos de su rubro, y espera la respuesta. Si no sabe algo, propón una opción razonable y pide que la confirme.

**Ronda 1, el negocio**
1. ¿Cómo se llama y a qué se dedica? ¿Quiénes son sus clientes?
2. ¿Qué lo diferencia, dónde atiende y tiene sitio web?
3. ¿Qué te preguntan más por WhatsApp? Idealmente 5 a 10 preguntas reales con la respuesta que das hoy.

**Ronda 2, el trabajo del agente**
4. ¿Qué debe lograr: resolver dudas, tomar horas, recibir pedidos o cotizaciones para que tú las cierres, o filtrar interesados?
5. ¿Cómo quieres que se llame y cómo debe hablar (tú o usted, cercano o formal)?
6. ¿Qué nunca debe decir, prometer o responder?

**Ronda 3, lo que sabe**
7. Productos o servicios con precio, y qué incluye cada uno. ¿Los precios se pueden decir por WhatsApp?
8. Formas de pago, despacho, garantías, cambios, condiciones.

**Ronda 4, los datos del cliente**
9. ¿Qué necesitas saber de cada persona para atenderla? ¿Cuáles son obligatorios antes de avanzar? Propón 3 a 6 campos según el rubro. Pocos: cada pregunta extra hace que la gente se vaya.
10. ¿Hay una pregunta que se deba hacer siempre? Cada rubro tiene la suya: alergias en un restaurante, patente en un taller, especie y peso en una veterinaria.

**Ronda 5, horario y agenda**
11. Horario de atención por día, con la pausa de almuerzo si hay.
12. Si toma horas: ¿cómo se llaman (cita, reserva, evaluación), cuánto duran, con cuánta anticipación, hasta cuántos días hacia adelante? ¿Usas Google Calendar?
    El kit maneja una sola agenda: un cliente por hora. Si atienden varios profesionales a la vez, díselo; por ahora conviene que el agente reciba la solicitud y una persona asigne.

**Ronda 6, las personas**
13. ¿Quién toma los casos difíciles y a qué WhatsApp le avisamos? Debe ser distinto del número del agente.
14. ¿Cuándo debe pasar la conversación a una persona, además de reclamos o si lo piden?
15. ¿Qué número usará? Lee `docs/3-conectar-whatsapp.md` y explica en simple el riesgo de la conexión no oficial. Que no use su número personal ni uno que el negocio no pueda perder.

Al terminar, muestra un resumen corto y pide el visto bueno antes de escribir archivos.

### Casos que piden cuidado
- **Salud:** el agente agenda y entrega información administrativa. No diagnostica, no indica remedios ni interpreta síntomas. No agregues campos de salud a la ficha; que el motivo de consulta sea general.
- **Legal y financiero:** informa servicios y toma datos de contacto. No aconseja.
- **Pagos:** entrega el medio de pago oficial del negocio. Nunca pide tarjetas ni claves.
- **Pedidos:** el agente toma el pedido y deriva; no cobra ni descuenta stock.

## Paso 3. Escribir la configuración

1. Copia `plantillas/universal/negocio.yaml` a la raíz y complétalo. Lee sus comentarios. Deja vacío lo que no aplique y no dejes ningún `[COMPLETAR]`.
2. Crea los archivos de `conocimiento/` partiendo de `plantillas/universal/informacion.md`. Si tiene muchos productos, un `.csv` con encabezados funciona mejor. Escribe solo datos confirmados.
3. En `reglas` pon las prohibiciones y particularidades; en `derivar_cuando`, frases que empiecen con "cuando".
4. Corre `python revisar.py` y corrige hasta que diga TODO BIEN.

## Paso 4. Probar sin WhatsApp

1. Crea `.env` copiando `.env.example`. Genera la clave con `python revisar.py --clave` y escríbela tú en `CLAVE_SESION` (esa sí puedes). Pide a la persona que abra el archivo y pegue su `ANTHROPIC_API_KEY`.
2. Pídele que corra `python probar.py` en su terminal y converse como si fuera un cliente. Sigue la lista de `docs/5-pruebas.md`.
3. Ajusta `negocio.yaml` y `conocimiento/` con lo que no le guste, y repite. No avances hasta que diga que respondería así.

## Paso 5. Publicar y conectar

En orden, un documento a la vez, verificando cada uno:
1. `docs/2-publicar-en-render.md`
2. `docs/3-conectar-whatsapp.md`
3. `docs/4-google-calendar.md`, solo si la agenda está activa.
4. `docs/5-pruebas.md`, ahora desde otro teléfono.

Antes de cada `git push`, comprueba con `git status` que `.env` no aparezca. El repositorio debe ser privado: contiene los datos del negocio.

## Paso 6. Entregar

Resume en pocas líneas: dirección del panel, cómo pausar al agente, cómo cambiar precios, cuánto pagará al mes y a quién. Recuérdale mirar el panel todos los días la primera semana: ahí aparecen las preguntas que faltan en `conocimiento/`.

## Si algo falla

Busca primero en `docs/6-errores.md`. Pide los registros de Render copiados como texto, no una foto, y que revise que no lleven claves.
