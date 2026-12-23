---
name: agente-whatsapp-corredores
description: Entrevista a un corredor o corredora de propiedades y monta su agente de WhatsApp con IA, que muestra propiedades, califica interesados en arriendo o compra y agenda visitas. Usar cuando quien pide el agente trabaja en corretaje, arriendo, venta o administración de propiedades.
---

# Agente de WhatsApp para corredores de propiedades

Es el mismo kit de `agente-whatsapp`, con la entrevista, la ficha y las reglas pensadas para corretaje. Sigue `CLAUDE.md`. Si ya existe `negocio.yaml`, pregunta qué quiere cambiar o en qué paso quedó.

## Paso 1. Preparar el computador

Igual que el Paso 1 de `.claude/skills/agente-whatsapp/SKILL.md`.

## Paso 2. Entrevista

Pide primero su planilla de propiedades o los enlaces de sus publicaciones, y lee eso antes de preguntar. Una ronda por mensaje; espera la respuesta.

**Ronda 1, la corredora**
1. ¿Nombre de la corredora y comunas donde trabaja?
2. ¿Arriendo, venta o ambos? ¿También administración?
3. ¿Qué la diferencia? ¿Nombre y tono del agente?

**Ronda 2, las propiedades**
4. Propiedades disponibles. Por cada una: código, operación, tipo, comuna y sector, dirección, precio (pesos o UF), gastos comunes, dormitorios, baños, metros, estacionamiento, bodega, mascotas (sí, no o se evalúa), renta mínima, desde cuándo, descripción y enlace al video.
   Acepta la planilla que ya use y conviértela tú. Marca lo que falte y pregúntalo; gastos comunes y mascotas son lo que más se olvida y lo que más preguntan.
5. ¿Cada cuánto cambia el listado y quién lo actualizará?

**Ronda 3, los requisitos**
6. Para arrendar: ¿cuánta renta pides respecto del arriendo, aceptas aval o complementar renta, antigüedad laboral, qué documentos, y qué pasa con independientes y extranjeros con papeles distintos?
7. Para comprar: ¿pides preaprobación antes de mostrar?
8. Garantía, comisión y mes adelantado: ¿cuánto y cuándo se paga? ¿El agente puede decirlo?
   Usa los números de la persona. No supongas "2,5 veces la renta" ni ningún otro requisito.

**Ronda 4, el filtro**
9. Muestra la ficha de `plantillas/corredores/negocio.yaml` y pregunta qué quitar o agregar, y qué es obligatorio antes de agendar. Recomienda no más de 6 obligatorios.
10. ¿Qué hacer con quien no cumple un requisito? Por defecto, el agente explica el requisito, pregunta por aval y ofrece otra propiedad. No rechaza.

**Ronda 5, las visitas**
11. ¿Qué días y horas muestras, cuánto dura una visita contando el traslado y con cuánta anticipación te sirve que te avisen?
12. ¿Quién muestra? El kit maneja una sola agenda. Si muestran varios corredores a la vez, díselo antes de seguir.
13. ¿Usas Google Calendar?

**Ronda 6, las personas**
14. ¿Quién toma ofertas, dueños que quieren entregar su propiedad y problemas de contratos? ¿A qué WhatsApp le avisamos? Debe ser distinto del número del agente.
15. ¿Qué número usará el agente? Lee `docs/3-conectar-whatsapp.md` y explica el riesgo. Si su número ya está publicado en portales, que no parta con ese: que pruebe con otro.

Muestra un resumen y pide el visto bueno antes de escribir archivos.

### Reglas que no se negocian
- El agente no pregunta ni filtra por nacionalidad, religión, orientación sexual, estado civil, embarazo, discapacidad ni salud, aunque lo pidan. Si lo piden, explica que es discriminación y que puede traer problemas legales, y ofrece filtrar por requisitos objetivos: respaldo de renta, aval, fecha, cantidad de personas según el tamaño.
- No pide por chat liquidaciones, cédula ni informes comerciales. Eso lo recibe una persona, por el canal que el negocio defina.
- No promete aprobación de créditos ni de arriendos.
- La dirección exacta se entrega al agendar, no antes.

## Paso 3. Escribir la configuración

1. Copia `plantillas/corredores/negocio.yaml` a la raíz y complétalo.
2. Crea `conocimiento/propiedades.csv` con los encabezados de `plantillas/corredores/propiedades.csv` y borra la fila de ejemplo. Para sacar una propiedad, `disponible` en `no`. Si un texto lleva punto y coma, ponlo entre comillas.
3. Crea `conocimiento/preguntas.md` con comisión, garantía, proceso de arriendo y de compra.
4. Corre `python revisar.py` hasta que diga TODO BIEN. Hasta unas 60 propiedades funciona cómodo; con más, cada respuesta cuesta más y conviene dejar las activas.

## Pasos 4 a 6

Sigue los Pasos 4, 5 y 6 de `.claude/skills/agente-whatsapp/SKILL.md` (probar, publicar, entregar). En las pruebas agrega las de corredores que están en `docs/5-pruebas.md`.

Al entregar, enséñale a actualizar el listado: abrir esta carpeta en Claude Code y decir "arrendé la EJ-01, sácala" o "agrega esta propiedad", revisar el cambio y publicar.
