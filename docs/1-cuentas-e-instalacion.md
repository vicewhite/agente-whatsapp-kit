# 1. Cuentas e instalación

## Cuentas (créalas con el correo del negocio)

| Cuenta | Para qué | Costo |
|---|---|---|
| Claude (claude.ai), plan Pro o superior | Usar Claude Code, que arma todo | US$20 al mes mientras construyes |
| Claude Console (platform.claude.com) | La IA que contesta. Es una cuenta aparte del plan Pro | Prepago, desde US$5 |
| GitHub (github.com) | Guardar tu agente en un repositorio privado | Gratis |
| Render (render.com) | El servidor y la base de datos | Unos US$14,50 al mes |
| Whapi (whapi.cloud) | Conectar WhatsApp | Gratis para probar; US$35 al mes |
| Google Cloud, opcional | Agendar en Google Calendar | Gratis, sin tarjeta |

En Claude Console: **API keys → Create key** y copia la clave (empieza con `sk-ant-`). Carga saldo en **Billing** y pon un tope de gasto mensual en **Limits**. Deja apagada la recarga automática al principio.

Usa cuentas separadas por negocio: si una clave se filtra, el daño queda en uno solo.

## Programas

**Windows** (en PowerShell, uno por uno; después cierra y abre PowerShell):

```
winget install Python.Python.3.13
winget install Git.Git
irm https://claude.ai/install.ps1 | iex
```

**Mac** (en Terminal):

```
xcode-select --install
curl -fsSL https://claude.ai/install.sh | bash
```

En Mac, instala Python desde python.org.

También puedes usar la pestaña **Code** de la app de escritorio de Claude en vez de la terminal.

La primera vez, Git pide tu nombre y correo:

```
git config --global user.name "Tu Nombre"
git config --global user.email "tu@correo.cl"
```
