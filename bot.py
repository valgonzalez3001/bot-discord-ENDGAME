import os
import asyncio
from dotenv import load_dotenv

import discord

from rag import answer_question, detect_response_language
from email_utils import send_unresolved_email

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")


def get_channel_id(name: str):
    value = os.getenv(name)
    if not value:
        return None

    value = value.strip()
    if not value:
        return None

    return int(value)


CHANNELS = {
    get_channel_id("GUIDE_CHANNEL_ID") or get_channel_id("GUIDE_CHANNEL_ID_ES"): {
        "knowledge_base": "es",
        "response_language": "es",
        "detect_response_language": False,
    },
    get_channel_id("GUIDE_CHANNEL_ID_EN"): {
        "knowledge_base": "en",
        "response_language": "en",
        "detect_response_language": True,
    },
    get_channel_id("ER2_ECHO_CHANNEL_ID") or 1498951277042995241: {
        "knowledge_base": "er2_echo",
        "response_language": "en",
        "detect_response_language": False,
    },
    get_channel_id("ER1_CLICK_TRAP_CHANNEL_ID") or 1498951252950913165: {
        "knowledge_base": "er1_click_trap",
        "response_language": "en",
        "detect_response_language": False,
    },
}
CHANNELS = {
    channel_id: language
    for channel_id, language in CHANNELS.items()
    if channel_id is not None
}

intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)

pending_questions = {}

DISCORD_MESSAGE_LIMIT = 2000


YES_WORDS = {
    "es": [
        "si", "sii", "siii", "yes", "y", "correcto",
        "resuelto", "gracias", "vale", "ok", "perfecto"
    ],
    "en": [
        "yes", "y", "yeah", "yep", "correct", "resolved",
        "thanks", "thank you", "ok", "perfect"
    ],
    "fi": [
        "kylla", "joo", "juu", "yes", "y", "oikein", "ratkaistu",
        "kiitos", "ok", "selva", "taydellinen"
    ],
    "sr": [
        "da", "yes", "y", "tacno", "reseno", "hvala", "ok",
        "savrseno", "да", "тачно", "решено", "хвала"
    ],
}

NO_WORDS = {
    "es": [
        "no", "nop", "nope", "negativo", "no resuelto",
        "no me sirve", "sigue sin estar claro"
    ],
    "en": [
        "no", "n", "nope", "not resolved", "not useful",
        "it is not clear", "still not clear"
    ],
    "fi": [
        "ei", "no", "n", "ei ratkennut", "ei hyodyllinen",
        "ei ole selvaa", "edelleen epaselvaa"
    ],
    "sr": [
        "ne", "no", "n", "nije reseno", "nije korisno",
        "nije jasno", "i dalje nije jasno", "не", "није решено",
        "није корисно", "није јасно"
    ],
}

MESSAGES = {
    "es": {
        "resolved": "Genial, hasta la proxima.",
        "unresolved": "Alguien se pondra en contacto contigo proximamente.",
        "email_error": "No he podido enviar el correo de aviso, pero la duda queda marcada como no resuelta.",
        "generation_error": "Ahora mismo no puedo consultar la guia. Alguien revisara tu duda proximamente.",
    },
    "en": {
        "resolved": "Great, see you next time.",
        "unresolved": "Someone will contact you soon.",
        "email_error": "I could not send the notification email, but the question has been marked as unresolved.",
        "generation_error": "I cannot check the guide right now. Someone will review your question soon.",
    },
    "fi": {
        "resolved": "Hienoa, nahdaan ensi kerralla.",
        "unresolved": "Joku ottaa sinuun pian yhteytta.",
        "email_error": "En voinut lahettaa ilmoitussahkopostia, mutta kysymys on merkitty ratkaisemattomaksi.",
        "generation_error": "En voi tarkistaa opasta juuri nyt. Joku tarkistaa kysymyksesi pian.",
    },
    "sr": {
        "resolved": "Odlicno, vidimo se sledeci put.",
        "unresolved": "Neko ce te uskoro kontaktirati.",
        "email_error": "Nisam mogao da posaljem email obavestenje, ali pitanje je oznaceno kao nereseno.",
        "generation_error": "Trenutno ne mogu da proverim vodic. Neko ce uskoro pregledati tvoje pitanje.",
    },
}


def is_yes(message: str, language: str) -> bool:
    text = message.lower().strip()
    return text in YES_WORDS.get(language, YES_WORDS["en"])


def is_no(message: str, language: str) -> bool:
    text = message.lower().strip()
    return text in NO_WORDS.get(language, NO_WORDS["en"])


def get_message_language(channel_config: dict, content: str) -> str:
    if channel_config["detect_response_language"]:
        return detect_response_language(content)

    return channel_config["response_language"]


def split_discord_message(content: str, limit: int = DISCORD_MESSAGE_LIMIT) -> list[str]:
    if len(content) <= limit:
        return [content]

    chunks = []
    remaining = content

    while len(remaining) > limit:
        split_at = remaining.rfind("\n\n", 0, limit)
        if split_at == -1:
            split_at = remaining.rfind("\n", 0, limit)
        if split_at == -1:
            split_at = remaining.rfind(" ", 0, limit)
        if split_at == -1:
            split_at = limit

        chunk = remaining[:split_at].strip()
        if chunk:
            chunks.append(chunk)

        remaining = remaining[split_at:].strip()

    if remaining:
        chunks.append(remaining)

    return chunks


async def send_discord_message(channel, content: str):
    for chunk in split_discord_message(content):
        await channel.send(chunk)


@client.event
async def on_ready():
    print(f"Bot conectado como {client.user}")
    print(f"Canales configurados: {CHANNELS}")


@client.event
async def on_message(message):
    if message.author.bot:
        return

    channel_config = CHANNELS.get(message.channel.id)
    if channel_config is None:
        return

    question_key = (message.channel.id, message.author.id)
    content = message.content.strip()

    if question_key in pending_questions:
        pending_question = pending_questions[question_key]
        original_question = pending_question["content"]
        response_language = pending_question["response_language"]
        messages = MESSAGES[response_language]

        if is_yes(content, response_language):
            await message.channel.send(messages["resolved"])
            del pending_questions[question_key]
            return

        if is_no(content, response_language):
            await message.channel.send(messages["unresolved"])

            try:
                send_unresolved_email(
                    username=str(message.author),
                    question=original_question,
                    channel_name=str(message.channel),
                    language=response_language,
                )
            except Exception as e:
                await message.channel.send(messages["email_error"])
                print(f"Error enviando email: {e}")

            del pending_questions[question_key]
            return

    response_language = get_message_language(channel_config, content)
    messages = MESSAGES[response_language]

    async with message.channel.typing():
        try:
            answer = await asyncio.to_thread(
                answer_question,
                content,
                channel_config["knowledge_base"],
                response_language,
            )
            await send_discord_message(message.channel, answer)
            pending_questions[question_key] = {
                "content": content,
                "response_language": response_language,
            }

        except Exception as e:
            print(f"Error generando respuesta: {e}")
            await message.channel.send(messages["generation_error"])


client.run(DISCORD_TOKEN)
