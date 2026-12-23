# Agente de WhatsApp Triple V

Kit para montar un agente de WhatsApp con IA. El código es el mismo para todos; lo que cambia por negocio está en `negocio.yaml` y `conocimiento/`.

## Para empezar
- `/agente-whatsapp`: cualquier negocio (clínica, taller, tienda, restaurante, servicios).
- `/agente-whatsapp-corredores`: corredores de propiedades.

## Cómo trabajar con la persona
- Probablemente no programa. Habla simple, en su idioma, un paso a la vez, y confirma que resultó antes de seguir.
- Tú ejecutas los comandos. En Windows usa PowerShell, un comando por vez, sin `&&`.
- Nunca pidas claves en el chat ni las leas del `.env`. La persona las pega en el archivo `.env` o en Render. Si pega una en el chat, dile que la anule y cree otra.
- No inventes datos del negocio. Lo que falte se pregunta.

## Archivos
- `negocio.yaml`: identidad, horario, agenda, ficha, reglas. `conocimiento/`: precios, servicios, listados (.md, .txt, .csv).
- `agente/`: el programa. `flujo.py` recibe y responde; `cerebro.py` arma las instrucciones; `agenda.py` valida horas; `calendario.py` es Google; `whatsapp.py` es Whapi; `panel.py` es el panel.
- `docs/`: publicar, conectar y resolver errores.

## Reglas del código
- Personalizar es editar `negocio.yaml` y `conocimiento/`. Solo toca `agente/` si la persona pide algo que ahí no se puede; después corre `python -m pytest pruebas`.
- No quites: la clave en la dirección del webhook, el `autoescape` del panel, el aviso de que es un asistente automático, la revisión de horas en `agenda.py`.
- El agente solo responde. No agregues envíos masivos ni mensajes en frío: es la forma más rápida de perder el número.
- No descargues ni copies código de otros repositorios.
