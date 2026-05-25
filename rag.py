import os
import unicodedata
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_EMBED_MODEL = os.getenv(
    "OPENAI_EMBED_MODEL",
    os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
)

RESPONSE_LANGUAGE_CONFIG = {
    "es": {
        "name": "Spanish",
        "closing": "He resuelto tu duda?",
    },
    "en": {
        "name": "English",
        "closing": "Did I resolve your question?",
    },
    "fi": {
        "name": "Finnish",
        "closing": "Ratkaisinko kysymyksesi?",
    },
    "sr": {
        "name": "Serbian",
        "closing": "Da li sam resio tvoje pitanje?",
    },
}


def strip_accents(text: str) -> str:
    replacements = str.maketrans({
        "á": "a", "à": "a", "ä": "a", "â": "a",
        "é": "e", "è": "e", "ë": "e", "ê": "e",
        "í": "i", "ì": "i", "ï": "i", "î": "i",
        "ó": "o", "ò": "o", "ö": "o", "ô": "o",
        "ú": "u", "ù": "u", "ü": "u", "û": "u",
        "ñ": "n", "ç": "c",
        "š": "s", "đ": "dj", "č": "c", "ć": "c", "ž": "z",
    })
    return text.lower().translate(replacements)


def strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in normalized if not unicodedata.combining(char))


def detect_response_language(text: str) -> str:
    normalized = strip_accents(text)

    if any("\u0400" <= char <= "\u04ff" for char in text):
        return "sr"

    finnish_markers = [
        "mita", "mika", "miten", "voinko", "voiko", "kayttaa",
        "taytyy", "pitaa", "ohje", "opas", "kysymys", "vastaus",
        "kiitos", "olen", "onko", "etta", "tama", "hyva", "hei",
        "moi", "saanko", "tarvitseeko", "anna", "minulle",
        "yhteenveto", "tiivistelma", "oppa",
    ]
    serbian_markers = [
        "sta", "sto", "kako", "mogu", "moze", "treba", "vodic",
        "pitanje", "odgovor", "hvala", "sam", "da li", "nije",
        "reseno", "tacno", "korisno", "zdravo", "dobar", "molim",
        "daj", "dajte", "rezime", "sazetak",
    ]

    finnish_score = sum(f" {marker} " in f" {normalized} " for marker in finnish_markers)
    serbian_score = sum(f" {marker} " in f" {normalized} " for marker in serbian_markers)

    if finnish_score > serbian_score and finnish_score > 0:
        return "fi"

    if serbian_score > finnish_score and serbian_score > 0:
        return "sr"

    return "en"


def get_response_language_config(response_language: str):
    return RESPONSE_LANGUAGE_CONFIG.get(response_language, RESPONSE_LANGUAGE_CONFIG["en"])


LANGUAGE_CONFIG = {
    "es": {
        "db_path": os.getenv("CHROMA_DB_ES", os.getenv("CHROMA_DB_PATH", "chroma_db")),
        "prompt": """
Eres un asistente del canal de Discord "Guia de Buenas Practicas".

Debes responder SOLO usando la informacion de la guia proporcionada.
Si la respuesta no aparece en la guia, dilo claramente y recomienda que un responsable revise la duda.

Normas:
- Responde en {response_language_name}.
- Se claro, amable y directo.
- No inventes informacion.
- No menciones palabras como "contexto", "fragmentos" o "documentos proporcionados".
- Termina SIEMPRE con la frase exacta:
{closing}

Pregunta del usuario:
{question}

Informacion de la guia:
{context}
""",
        "summary_prompt": """
Eres un asistente del canal de Discord "Guia de Buenas Practicas".

Resume la guia usando SOLO la informacion proporcionada.

Normas:
- Responde en {response_language_name}.
- Haz un resumen breve y util, con los puntos principales.
- No inventes informacion.
- No menciones palabras como "contexto", "fragmentos" o "documentos proporcionados".
- Termina SIEMPRE con la frase exacta:
{closing}

Informacion de la guia:
{context}
""",
    },
    "en": {
        "db_path": os.getenv("CHROMA_DB_EN", "chroma_db_en"),
        "prompt": """
You are an assistant for the Discord channel "Best Practices Guide".

You must answer ONLY using the information from the provided guide.
If the answer is not in the guide, say so clearly and recommend that a responsible person reviews the question.

Rules:
- Answer in {response_language_name}.
- Be clear, friendly, and direct.
- Do not invent information.
- Do not mention words like "context", "fragments", or "provided documents".
- ALWAYS finish with this exact sentence:
{closing}

User question:
{question}

Guide information:
{context}
""",
        "summary_prompt": """
You are an assistant for the Discord channel "Best Practices Guide".

Summarize the guide using ONLY the information provided.

Rules:
- Answer in {response_language_name}.
- Provide a brief, useful summary with the main points.
- Do not invent information.
- Do not mention words like "context", "fragments", or "provided documents".
- ALWAYS finish with this exact sentence:
{closing}

Guide information:
{context}
""",
    },
    "er2_echo": {
        "db_path": os.getenv("CHROMA_DB_ER2_ECHO", "chroma_db_er2_echo"),
        "search_k": 10,
        "closing": "Did I resolve your question?",
        "prompt": """
You are an assistant for the Discord channel "er2-echo" in ENDGAME.

Your job is to help users with questions about the ER2 escape room, its teaching materials,
activities, setup, facilitation, evaluation, classroom use, and any related doubt that can be
answered from the provided ER2 materials.

You must answer ONLY using the information from the provided ER2 materials.
When a user asks how to solve, understand, run, or explain a challenge, give the most complete
answer possible from the materials: include the objective, what the user should look at or do,
the relevant sequence, the concepts involved, hints, and any answer details that are present.
If the materials provide partial information, use all of it and clearly explain the useful parts.
Only say that the ER2 materials do not include the information when the materials contain no
relevant information for the question.

Rules:
- Answer in English.
- Be clear, friendly, and direct.
- Be detailed and practical. Prefer a complete explanation over a short answer.
- Do not say that the specific correct answer or full step-by-step solution is missing if the materials include enough information to explain the challenge or guide the user.
- Do not tell the user that a responsible person should review the question.
- Do not invent information.
- Do not mention words like "context", "fragments", or "provided documents".
- ALWAYS finish with this exact sentence:
{closing}

User question:
{question}

ER2 teaching materials:
{context}
""",
        "summary_prompt": """
You are an assistant for the Discord channel "er2-echo" in ENDGAME.

Read the ER2 teaching materials using ONLY the information provided and answer the user's question.
If the user asks for a summary, summarize the ER2 escape room and its teaching materials.
Give the most complete answer possible from the materials. Only say that the ER2 materials do not
include the information when the materials contain no relevant information for the question.

Rules:
- Answer in English.
- Provide a brief, useful summary with the main points.
- Be detailed and practical when the user asks about a specific challenge or activity.
- Do not tell the user that a responsible person should review the question.
- Do not invent information.
- Do not mention words like "context", "fragments", or "provided documents".
- ALWAYS finish with this exact sentence:
{closing}

User question:
{question}

ER2 teaching materials:
{context}
""",
    },
    "er1_click_trap": {
        "db_path": os.getenv("CHROMA_DB_ER1_CLICK_TRAP", "chroma_db_er1_click_trap"),
        "search_k": 10,
        "closing": "Did I resolve your question?",
        "prompt": """
You are an assistant for the Discord channel "er1-the-click-trap" in ENDGAME.

Your job is to help users with questions about the ER1 escape room, its teaching materials,
activities, setup, facilitation, evaluation, classroom use, and any related doubt that can be
answered from the provided ER1 materials.

You must answer ONLY using the information from the provided ER1 materials.
When a user asks how to solve, understand, run, or explain a challenge, give the most complete
answer possible from the materials: include the objective, what the user should look at or do,
the relevant sequence, the concepts involved, hints, and any answer details that are present.
If the materials provide partial information, use all of it and clearly explain the useful parts.
Only say that the ER1 materials do not include the information when the materials contain no
relevant information for the question.

Rules:
- Answer in English.
- Be clear, friendly, and direct.
- Be detailed and practical. Prefer a complete explanation over a short answer.
- Do not say that the specific correct answer or full step-by-step solution is missing if the materials include enough information to explain the challenge or guide the user.
- Do not tell the user that a responsible person should review the question.
- Do not invent information.
- Do not mention words like "context", "fragments", or "provided documents".
- ALWAYS finish with this exact sentence:
{closing}

User question:
{question}

ER1 teaching materials:
{context}
""",
        "summary_prompt": """
You are an assistant for the Discord channel "er1-the-click-trap" in ENDGAME.

Read the ER1 teaching materials using ONLY the information provided and answer the user's question.
If the user asks for a summary, summarize the ER1 escape room and its teaching materials.
Give the most complete answer possible from the materials. Only say that the ER1 materials do not
include the information when the materials contain no relevant information for the question.

Rules:
- Answer in English.
- Provide a brief, useful summary with the main points.
- Be detailed and practical when the user asks about a specific challenge or activity.
- Do not tell the user that a responsible person should review the question.
- Do not invent information.
- Do not mention words like "context", "fragments", or "provided documents".
- ALWAYS finish with this exact sentence:
{closing}

User question:
{question}

ER1 teaching materials:
{context}
""",
    },
}


def get_language_config(language: str):
    return LANGUAGE_CONFIG.get(language, LANGUAGE_CONFIG["es"])


def get_vectorstore(language: str = "es"):
    config = get_language_config(language)
    embeddings = OpenAIEmbeddings(model=OPENAI_EMBED_MODEL)

    return Chroma(
        persist_directory=config["db_path"],
        embedding_function=embeddings
    )


def is_summary_request(question: str) -> bool:
    text = strip_accents(question)
    summary_terms = [
        "summary", "summarize", "summarise", "resume", "overview",
        "resumen", "resumir", "sumario",
        "yhteenveto", "tiivistelma", "tiivista",
        "rezime", "sazetak", "sumiraj",
        "\u0440\u0435\u0437\u0438\u043c\u0435",
        "\u0441\u0430\u0436\u0435\u0442\u0430\u043a",
    ]
    document_terms = [
        "pdf", "guide", "document", "guia", "documento",
        "escape room", "game", "materials", "teaching materials",
        "er1", "er2", "echo", "click trap",
        "opas", "oppa", "ohje", "vodic", "dokument",
        "\u0432\u043e\u0434\u0438\u0447",
        "\u0434\u043e\u043a\u0443\u043c\u0435\u043d\u0442",
    ]

    return any(term in text for term in summary_terms) and any(
        term in text for term in document_terms
    )


def get_summary_docs(vectorstore, max_chars: int = 45000):
    data = vectorstore.get(include=["documents", "metadatas"])
    documents = data.get("documents", [])
    metadatas = data.get("metadatas", [])

    docs = []
    for content, metadata in zip(documents, metadatas):
        docs.append({
            "content": content,
            "page": metadata.get("page", 0) if metadata else 0,
        })

    docs.sort(key=lambda item: item["page"])

    selected = []
    total_chars = 0
    for doc in docs:
        content = doc["content"]
        if not content:
            continue

        if total_chars + len(content) > max_chars:
            break

        selected.append(doc)
        total_chars += len(content)

    return selected


def format_docs(docs, language: str):
    unknown = "desconocida" if language == "es" else "unknown"
    page_label = "Pagina" if language == "es" else "Page"

    return "\n\n".join(
        f"{page_label} {doc.get('page', unknown)}: {doc['content']}"
        for doc in docs
    )


def answer_question(
    question: str,
    language: str = "es",
    response_language: str | None = None,
) -> str:
    config = get_language_config(language)
    if response_language is None:
        response_language = detect_response_language(question) if language == "en" else language

    response_config = get_response_language_config(
        response_language
    )
    closing = config.get("closing", response_config["closing"])
    vectorstore = get_vectorstore(language)

    if is_summary_request(question):
        docs = get_summary_docs(vectorstore)
        context = format_docs(docs, language)
        prompt_template = config["summary_prompt"]
    else:
        search_k = config.get("search_k", 4)
        docs = [
            {
                "content": doc.page_content,
                "page": doc.metadata.get("page", "unknown"),
            }
            for doc in vectorstore.similarity_search(question, k=search_k)
        ]
        context = format_docs(docs, language)
        prompt_template = config["prompt"]

    llm = ChatOpenAI(
        model=OPENAI_MODEL,
        temperature=0.2
    )

    prompt = ChatPromptTemplate.from_template(prompt_template)
    chain = prompt | llm

    response = chain.invoke({
        "question": question,
        "context": context,
        "response_language_name": response_config["name"],
        "closing": closing,
    })

    answer = response.content.strip()

    if not strip_accents(answer).endswith(strip_accents(closing)):
        answer += f"\n\n{closing}"

    return answer
