import argparse
import os
import shutil
from dotenv import load_dotenv

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

OPENAI_EMBED_MODEL = os.getenv(
    "OPENAI_EMBED_MODEL",
    os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
)

LANGUAGE_CONFIG = {
    "es": {
        "pdf_path": os.getenv("PDF_PATH_ES", os.getenv("PDF_PATH", "data/guia_buenas_practicas.pdf")),
        "db_path": os.getenv("CHROMA_DB_ES", os.getenv("CHROMA_DB_PATH", "chroma_db")),
    },
    "en": {
        "pdf_path": os.getenv("PDF_PATH_EN", "data/best_practices_EN.pdf"),
        "db_path": os.getenv("CHROMA_DB_EN", "chroma_db_en"),
    },
    "er2_echo": {
        "pdf_path": os.getenv("PDF_PATH_ER2_ECHO", "data/ES_ENDGAME_ER2_TeachingMaterials.pdf"),
        "db_path": os.getenv("CHROMA_DB_ER2_ECHO", "chroma_db_er2_echo"),
    },
    "er1_click_trap": {
        "pdf_path": os.getenv("PDF_PATH_ER1_CLICK_TRAP", "data/ES_ENDGAME_ER1_GuiaDidactica.pdf"),
        "db_path": os.getenv("CHROMA_DB_ER1_CLICK_TRAP", "chroma_db_er1_click_trap"),
    },
}


def parse_args():
    parser = argparse.ArgumentParser(description="Create the Chroma vector database for a guide PDF.")
    parser.add_argument("--lang", choices=LANGUAGE_CONFIG.keys(), default="es")
    parser.add_argument("--pdf", help="Override the configured PDF path.")
    parser.add_argument("--db", help="Override the configured Chroma database path.")
    parser.add_argument("--reset", action="store_true", help="Delete the target database before ingesting.")
    return parser.parse_args()


def main():
    args = parse_args()
    config = LANGUAGE_CONFIG[args.lang]
    pdf_path = args.pdf or config["pdf_path"]
    db_path = args.db or config["db_path"]

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"No existe el PDF: {pdf_path}")

    if args.reset and os.path.exists(db_path):
        shutil.rmtree(db_path)

    print(f"Cargando PDF ({args.lang}): {pdf_path}")

    loader = PyPDFLoader(pdf_path)
    documents = loader.load()

    print(f"Documentos cargados: {len(documents)} paginas")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=150
    )

    chunks = splitter.split_documents(documents)

    print(f"Fragmentos generados: {len(chunks)}")

    embeddings = OpenAIEmbeddings(model=OPENAI_EMBED_MODEL)

    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=db_path
    )

    print(f"Base vectorial creada correctamente en: {db_path}")


if __name__ == "__main__":
    main()
