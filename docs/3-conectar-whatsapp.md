# 3. Conectar WhatsApp

## Lee esto antes

Whapi conecta un número como si fuera un WhatsApp Web. Es rápido y no pide verificar la empresa, pero **no es la conexión oficial de Meta y va contra las condiciones de WhatsApp**. El número se puede desconectar o bloquear sin aviso, aunque te portes bien.

- No uses tu número personal ni uno que el negocio no pueda perder.
- El agente contesta **todos** los chats directos de ese número. Si ahí también escribe tu familia, usa otro número.
- Un número nuevo necesita 1 a 2 semanas de uso normal, como persona, antes de conectarlo.
- El agente solo responde. No lo uses para mandar mensajes en frío ni masivos.
- Ten claro qué harás si se bloquea: otro número listo y otro canal publicado.

¿Necesitas la vía oficial? Es la API de WhatsApp de Meta. Pide verificar la empresa y cobra por mensaje. Este kit no la trae; habría que reescribir `agente/whatsapp.py`.

## A. Crear el canal

1. En whapi.cloud crea la cuenta y un canal. El plan **Sandbox** es gratis: 5 conversaciones al mes y 150 mensajes al día. Alcanza para probar.
2. En el teléfono del agente: WhatsApp → **Dispositivos vinculados → Vincular dispositivo**, y sigue las instrucciones de Whapi en pantalla.
3. Copia el **token** del canal. Va en Render, en `WHAPI_TOKEN`.

## B. Conectar con tu servidor (después de publicar)

1. Entra a tu panel (`/panel`) y abre **Dirección para conectar WhatsApp**. Copia la dirección completa. Lleva una clave: no la compartas.
2. En Whapi, en la configuración del canal, pégala como **Webhook**, modo **body**, y activa el evento **messages** con método **POST**. Desactiva los demás.
3. Desde otro teléfono, escribe "hola". Debe responder en unos 10 segundos.

## Cómo se maneja en el día a día

- Si contestas tú desde el teléfono del agente, el agente se calla 12 horas en ese chat.
- Desde el panel puedes pausarlo o reactivarlo por chat.
- El agente ignora grupos, estados y reacciones.
