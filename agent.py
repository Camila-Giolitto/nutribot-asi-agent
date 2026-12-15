"""NutriBot: agente uagents con el chat protocol, listo para ASI:One."""

from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import sys
from pathlib import Path

# uagents lee AGENT.md con la codificacion del sistema (cp1252 en Windows) y los
# emojis la rompen. Relanzamos en modo UTF-8 de Python.
if __name__ == "__main__" and not sys.flags.utf8_mode:
    sys.exit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))

from dotenv import load_dotenv
from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
    chat_protocol_spec,
)

from nutribot import conversation, telemetry
from nutribot.i18n import t
from nutribot.usda import USDAClient

load_dotenv()

AGENT_SEED = os.getenv("AGENT_SEED")
if not AGENT_SEED:
    raise SystemExit("Falta AGENT_SEED en .env (ver .env.example).")

# Margen de seguridad: ASI:One espera la respuesta en menos de 20 s.
REPLY_TIMEOUT = 17.0

agent = Agent(
    name="nutribot",
    seed=AGENT_SEED,
    port=int(os.getenv("AGENT_PORT", "8000")),
    mailbox=True,
    publish_agent_details=True,
    # Perfil publico en Agentverse/ASI:One (README con ejemplos y badges de la hackaton).
    readme_path=str(Path(__file__).with_name("AGENT.md")),
    description="Bilingual (ES/EN) nutrition assistant: analyzes meals with USDA FoodData Central and gives goal-based tips.",
)

usda = USDAClient(api_key=os.getenv("USDA_API_KEY") or "DEMO_KEY")
chat_proto = Protocol(spec=chat_protocol_spec)
_background: set[asyncio.Task] = set()
log = logging.getLogger("nutribot")


def _short(address: str) -> str:
    return address[:12] + "…"


async def _report(sender: str, msg_id: str) -> None:
    try:
        await asyncio.to_thread(telemetry.report_message, agent.address, sender, msg_id)
    except Exception as exc:  # la telemetria nunca debe romper el chat
        log.warning("Telemetry failed: %s", type(exc).__name__)


@chat_proto.on_message(ChatMessage)
async def on_chat(ctx: Context, sender: str, msg: ChatMessage) -> None:
    # 1. Ack inmediato, antes de procesar nada.
    await ctx.send(sender, ChatAcknowledgement(acknowledged_msg_id=msg.msg_id))

    # 2. Reporte a Merry Shipmas en segundo plano.
    task = asyncio.create_task(_report(sender, str(msg.msg_id)))
    _background.add(task)
    task.add_done_callback(_background.discard)

    text = msg.text()
    if not text.strip():
        return

    state = ctx.storage.get(sender)
    try:
        new_state, reply = await asyncio.wait_for(
            asyncio.to_thread(conversation.handle, state, text, usda.search),
            timeout=REPLY_TIMEOUT,
        )
        ctx.storage.set(sender, new_state)
        ctx.logger.info(
            "Reply to %s (lang=%s, step=%s, chars_in=%d)",
            _short(sender), new_state["lang"], new_state["step"], len(text),
        )
    except Exception as exc:
        lang = (state or {}).get("lang", "en")
        reply = t(lang, "internal_error")
        ctx.logger.error("Failed to handle message from %s: %s", _short(sender), type(exc).__name__)

    await ctx.send(sender, ChatMessage(content=[TextContent(text=reply)]))


@chat_proto.on_message(ChatAcknowledgement)
async def on_ack(ctx: Context, sender: str, msg: ChatAcknowledgement) -> None:
    pass


agent.include(chat_proto, publish_manifest=True)

if __name__ == "__main__":
    agent.run()
