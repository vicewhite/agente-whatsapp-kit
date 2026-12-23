# 4. Google Calendar (opcional)

Sin esto el agente igual toma horas: quedan **pendientes** en el panel y las confirmas tú. Con Calendar, revisa tu disponibilidad y confirma solo.

Los nombres de los botones cambian seguido; si uno no calza, busca el más parecido.

1. Entra a console.cloud.google.com con la cuenta de Google **dueña del calendario**. Crea un proyecto. No actives la prueba gratis ni pongas tarjeta.
2. **APIs y servicios → Biblioteca** → busca "Google Calendar API" → **Habilitar**.
3. **Google Auth Platform** (o Pantalla de consentimiento) → completa el nombre, tu correo y tipo **Externo**.
   - Página principal: `https://TU-SERVICIO.onrender.com/`
   - Política de privacidad: `https://TU-SERVICIO.onrender.com/privacidad` (el kit ya la trae)
4. **Clientes → Crear cliente → Aplicación web**. En **URI de redireccionamiento autorizados** pega exactamente:
   `https://TU-SERVICIO.onrender.com/google/retorno`
5. Copia el **ID de cliente** y el **Secreto**. En Render → tu servicio → **Environment** (Ambiente) agrega `GOOGLE_CLIENT_ID` y `GOOGLE_CLIENT_SECRET`. Guarda y espera a que se publique.
6. **Público → Publicar aplicación** (estado "En producción"). Hazlo **antes** de conectar. En estado "En prueba", Google corta el permiso cada 7 días.
   - Si el botón está desactivado, hay más personas reportando lo mismo sin solución clara. Agrega tu correo como **usuario de prueba**: funciona igual, pero tendrás que volver a conectar cada semana. El panel te avisa.
7. En tu panel, **Conectar Google Calendar**. Como la app es tuya y Google no la revisó, muestra una advertencia: **Configuración avanzada → Ir a...**. Marca la casilla del calendario y acepta.
8. Pide una hora por WhatsApp y comprueba que aparece en tu calendario.

El agente usa el calendario principal de esa cuenta. Los eventos marcados como "Libre" no bloquean horas.
