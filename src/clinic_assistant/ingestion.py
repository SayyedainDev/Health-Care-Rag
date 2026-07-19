"""Document ingestion: load clinic policy files, chunk them, build the FAISS index."""

from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from clinic_assistant.config import Settings


def load_documents(docs_dir: Path) -> list[Document]:
    """Load every .txt policy document from the data directory."""
    loader = DirectoryLoader(
        str(docs_dir),
        glob="**/*.txt",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
    )
    docs = loader.load()
    if not docs:
        raise ValueError(f"No .txt files found in {docs_dir}")
    return docs


def chunk_documents(docs: list[Document], settings: Settings) -> list[Document]:
    """Split documents into overlapping chunks sized for retrieval."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    return splitter.split_documents(docs)


def build_vector_store(settings: Settings) -> FAISS:
    """Full ingestion pipeline: load -> chunk -> embed -> index."""
    print(f"Ingesting clinic documents from {settings.docs_dir} ...")
    docs = load_documents(settings.docs_dir)
    chunks = chunk_documents(docs, settings)
    print(f"Loaded {len(docs)} documents -> {len(chunks)} chunks")

    embeddings = HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        encode_kwargs={"normalize_embeddings": True},
    )
    return FAISS.from_documents(chunks, embeddings)
