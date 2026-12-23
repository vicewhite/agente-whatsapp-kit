# 7. Mantenerlo

**Cambiar precios, horario o textos.** Abre esta carpeta en Claude Code y pídelo: "sube el precio del corte a $15.000". Revisa el cambio, prueba y publica:

```
git add .
git commit -m "Actualiza precios"
git push
```

Render lo publica solo en unos minutos. Las conversaciones no se pierden.

**Cada semana.** Mira en el panel las conversaciones que se derivaron: son las respuestas que faltan en `conocimiento/`. Revisa el saldo en Claude Console.

**Si una clave se filtró.** Crea una nueva, reemplázala en Render y borra la antigua, en ese orden. Si se filtró la dirección del webhook, cambia `CLAVE_SESION` en Render y copia la nueva dirección en Whapi.

**Si se bloquea el número.** Vincula otro número en el mismo canal de Whapi. El panel y el historial no se pierden, porque están en tu base de datos.

**Datos personales.** Guardas nombres, teléfonos y conversaciones: cuídalos. No pidas más de lo que necesitas, limita quién tiene la contraseña del panel y borra los datos de quien lo pida, con el botón **Borrar sus datos**. La página `/privacidad` informa lo básico; adáptala si tu caso lo exige. No es asesoría legal.
