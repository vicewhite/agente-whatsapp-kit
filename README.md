# Agente de WhatsApp Triple V

Un agente de WhatsApp con IA que responde con la información de tu negocio, anota los datos del cliente, toma horas y le pasa la conversación a una persona cuando hace falta. Sirve para cualquier rubro. Trae una versión lista para corredores de propiedades.

No necesitas programar: Claude te entrevista y completa la configuración.

## Empezar

1. Abre esta carpeta en Claude Code.
2. Escribe `/agente-whatsapp` o, si eres corredor de propiedades, `/agente-whatsapp-corredores`.
3. Responde las preguntas.

Guía completa: https://guias.triplevgroup.cl/agente-whatsapp/

## Qué hace

- Responde solo con lo que le entregas y dice cuando no sabe algo.
- Toma, cambia y cancela horas, revisando tu horario y tu Google Calendar.
- Se calla cuando contestas tú.
- Panel con conversaciones, ficha, etapas y exportación a Excel.
- Página de privacidad y borrado de datos por cliente.

## Qué no hace

- No envía mensajes masivos ni inicia conversaciones.
- No cobra, no maneja stock y no escucha audios.
- Maneja una sola agenda.
- No usa la conexión oficial de Meta, sino Whapi, y eso tiene riesgos. Lee `docs/3-conectar-whatsapp.md`.

## Seguridad

Este repositorio es solo texto. Si encuentras una copia con archivos `.zip` o `.exe`, no es la nuestra. Descárgalo únicamente desde https://guias.triplevgroup.cl o https://github.com/vicewhite/agente-whatsapp-kit.

Las claves van en `.env` (en tu computador) o en Render. Si subes tu agente a GitHub, que sea en un repositorio **privado**. No uses "Fork": quedaría público.

## Licencia

MIT. Úsalo y modifícalo, también para trabajos con clientes. Se entrega sin garantía.

Hecho por [Triple V Group](https://triplevgroup.cl), Santiago de Chile.
