# 6. Errores y soluciones

## Encender y publicar

| Qué ves | Causa | Solución |
|---|---|---|
| `Faltan variables de entorno` | Falta un valor en Render | Environment → agrégalo → guarda |
| `Falta DATABASE_URL` | Se creó el servidor sin la base | Créalo con **New → Blueprint** |
| `Quedan datos marcados como [COMPLETAR]` | Entrevista a medias | Corre `python revisar.py` |
| `negocio.yaml esta mal escrito` | Un dos puntos, comilla o sangría | Pide a Claude que lo corrija. Los textos con `:` van entre comillas |
| PowerShell: `'&&' no es un separador válido` | PowerShell antiguo | Un comando por línea |
| PowerShell: `la ejecución de scripts está deshabilitada` | Intentaste activar el entorno | No hace falta: usa `.venv\Scripts\python` |
| `python` abre la Microsoft Store | Python no está instalado | Instálalo y abre otra ventana |

## No responde en WhatsApp

Revisa en orden:
1. ¿`/salud` responde? Si no, mira los Logs.
2. ¿Los Logs muestran `POST /webhook/***` al escribir? Si no aparece nada, la dirección o el evento están mal en Whapi. Si dice `404`, la clave de la dirección no calza: cópiala de nuevo desde el panel.
3. ¿El chat está en pausa en el panel? Pasa si contestaste tú o si se derivó.
4. ¿El canal sigue conectado en Whapi? ¿Se acabó el límite del Sandbox?
5. "Tuve un problema técnico": mira los Logs. `credit balance` es falta de saldo en Claude Console; `401` es una clave mala.

## Google Calendar

| Qué ves | Causa | Solución |
|---|---|---|
| `redirect_uri_mismatch` | La dirección no es idéntica | Copia exacta, con `https` y `/google/retorno` |
| `403 access_denied` | App en prueba y tu correo no está | Publica la app o agrégate como usuario de prueba |
| `invalid_client` | Secreto cortado al pegar | El Log muestra su largo; compáralo con el original (nos faltaba un solo carácter) |
| Funciona y muere a los 7 días | App "En prueba" | Publícala y vuelve a conectar |
| Conecta, pero las horas quedan pendientes | No marcaste la casilla | Conecta de nuevo y márcala |

## Responde mal

| Qué pasa | Dónde se arregla |
|---|---|
| Inventa o da un precio viejo | `conocimiento/`: agrega el dato o corrígelo |
| Se pone largo o suena raro | `agente.tono` y `reglas` en `negocio.yaml` |
| Pregunta demasiado | Menos campos con `obligatoria: true` |
| Deriva muy poco | Más frases en `derivar_cuando` |
| Mezcla propiedades | Un código único por fila y menos filas |

Después de cada cambio: `python revisar.py`, `python probar.py` y publicar.
