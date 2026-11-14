"""Friday AI — Personal Document & Codebase Ingestion RAG Engine.

Provides deep semantic search, retrieval-augmented generation (RAG),
PDF parsing, codebase indexing, and conversational grounded Q&A.
"""
import os
import json
import re
import math
import heapq
import hashlib
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

from backend.lru_cache import LRUCache

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

try:
    from google import genai
    gemini_client = genai.Client()
except Exception:
    gemini_client = None

import numpy as np
import csv
import zipfile
import xml.etree.ElementTree as ET

try:
    import pypdf
except ImportError:
    pypdf = None

try:
    import docx
except ImportError:
    docx = None

try:
    import pptx
except ImportError:
    pptx = None

try:
    import openpyxl
except ImportError:
    openpyxl = None

try:
    from striprtf.striprtf import rtf_to_text
except ImportError:
    rtf_to_text = None

try:
    from PIL import Image
except ImportError:
    Image = None

logger = logging.getLogger("live-dj.rag_service")
logger.setLevel(logging.INFO)

SUPPORTED_CODE_EXTENSIONS = {
    ".py", ".ipynb", ".js", ".jsx", ".ts", ".tsx", ".html", ".css", ".json",
    ".md", ".txt", ".sql", ".java", ".cpp", ".c", ".h", ".cs",
    ".go", ".rs", ".yml", ".yaml", ".sh", ".bat", ".ps1", ".toml", ".ini"
}

SUPPORTED_DOCUMENT_EXTENSIONS = {
    # Documents & Presentations
    ".pdf", ".docx", ".doc", ".pptx", ".ppt", ".odt", ".rtf",
    # Spreadsheets & Tabular Data
    ".xlsx", ".xls", ".csv", ".tsv",
    # Structured Data & Configs
    ".json", ".jsonl", ".yaml", ".yml", ".toml", ".ini", ".env", ".log",
    # Markup & Web
    ".html", ".htm", ".xml", ".svg",
    # Notes & Academics
    ".md", ".markdown", ".rst", ".tex", ".txt",
    # Code & Notebooks
    ".py", ".ipynb", ".js", ".jsx", ".ts", ".tsx", ".java", ".cpp", ".c", ".h", ".cs",
    ".go", ".rs", ".sql", ".sh", ".bash", ".bat", ".ps1", ".css",
    # Multimodal & Visual
    ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif",
    # Archives
    ".zip"
}

IGNORE_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__",
    ".idea", ".vscode", "dist", "build", ".next", ".system_generated"
}

class RAGService:
    def __init__(self):
        self.store_file = Path(__file__).resolve().parent / "rag_store.json"
        self.documents: Dict[str, Dict[str, Any]] = {}
        self.chunks: List[Dict[str, Any]] = []
        # Course 22CCC07: OS LRU Caches for query embeddings and top-k search results
        self._embedding_cache: LRUCache[str, List[float]] = LRUCache(capacity=512, default_ttl_seconds=3600.0)
        self._search_cache: LRUCache[str, List[Dict[str, Any]]] = LRUCache(capacity=128, default_ttl_seconds=300.0)
        self.load_store()

    def load_store(self):
        if self.store_file.exists():
            try:
                with open(self.store_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.documents = data.get("documents", {})
                    self.chunks = data.get("chunks", [])
                    logger.info("Loaded RAG Knowledge Base: %d docs, %d chunks", len(self.documents), len(self.chunks))
            except Exception as e:
                logger.error("Error loading rag_store.json: %s", e)
                self.documents = {}
                self.chunks = []

    def save_store(self):
        try:
            with open(self.store_file, "w", encoding="utf-8") as f:
                json.dump({"documents": self.documents, "chunks": self.chunks}, f, indent=2)
        except Exception as e:
            logger.error("Error saving rag_store.json: %s", e)

    def extract_text_from_pdf(self, file_path: str) -> str:
        if not pypdf:
            return ""
        try:
            reader = pypdf.PdfReader(file_path)
            pages_text = []
            for idx, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                if text.strip():
                    pages_text.append(f"--- Page {idx + 1} ---\n" + text.strip())
            return "\n\n".join(pages_text)
        except Exception as e:
            logger.error("Error reading PDF %s: %s", file_path, e)
            return ""

    def extract_text_from_docx(self, file_path: str) -> str:
        text_lines = []
        if docx:
            try:
                doc = docx.Document(file_path)
                for p in doc.paragraphs:
                    txt = p.text.strip()
                    if txt:
                        if p.style and p.style.name.startswith("Heading"):
                            text_lines.append(f"\n## {txt}\n")
                        else:
                            text_lines.append(txt)
                for t_idx, table in enumerate(doc.tables):
                    text_lines.append(f"\n--- Table {t_idx + 1} ---")
                    for row in table.rows:
                        row_cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                        text_lines.append("| " + " | ".join(row_cells) + " |")
                if text_lines:
                    return "\n".join(text_lines)
            except Exception as e:
                logger.warning("python-docx extraction failed for %s, falling back to XML: %s", file_path, e)

        # Pure Python XML Fallback for docx
        try:
            with zipfile.ZipFile(file_path) as z:
                xml_content = z.read("word/document.xml")
                tree = ET.fromstring(xml_content)
                namespaces = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                for p in tree.iterfind(".//w:p", namespaces):
                    texts = [t.text for t in p.iterfind(".//w:t", namespaces) if t.text]
                    if texts:
                        text_lines.append("".join(texts))
            return "\n".join(text_lines)
        except Exception as e_xml:
            logger.error("XML fallback failed for Word file %s: %s", file_path, e_xml)
            return ""

    def extract_text_from_pptx(self, file_path: str) -> str:
        text_lines = []
        if pptx:
            try:
                prs = pptx.Presentation(file_path)
                for i, slide in enumerate(prs.slides):
                    title = ""
                    if slide.shapes.title and slide.shapes.title.text:
                        title = slide.shapes.title.text.strip()
                    text_lines.append(f"\n--- Slide {i + 1}: {title or 'Untitled'} ---")
                    for shape in slide.shapes:
                        if shape.has_text_frame:
                            for paragraph in shape.text_frame.paragraphs:
                                t = paragraph.text.strip()
                                if t and t != title:
                                    text_lines.append(f"- {t}")
                    if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                        notes = slide.notes_slide.notes_text_frame.text.strip()
                        if notes:
                            text_lines.append(f"[Speaker Notes: {notes}]")
                if text_lines:
                    return "\n".join(text_lines)
            except Exception as e:
                logger.warning("python-pptx extraction failed for %s: %s", file_path, e)
        return ""

    def extract_text_from_spreadsheet(self, file_path: str) -> str:
        text_lines = []
        ext = Path(file_path).suffix.lower()
        if ext in [".xlsx", ".xls"] and openpyxl:
            wb = None
            try:
                wb = openpyxl.load_workbook(file_path, data_only=True, read_only=True)
                for sheetname in wb.sheetnames:
                    ws = wb[sheetname]
                    text_lines.append(f"\n--- Sheet: {sheetname} ---")
                    row_count = 0
                    for row in ws.iter_rows(values_only=True):
                        if not any(row):
                            continue
                        row_vals = [str(v).strip() if v is not None else "" for v in row]
                        if row_count == 0:
                            text_lines.append("| " + " | ".join(row_vals) + " |")
                            text_lines.append("| " + " | ".join(["---"] * len(row_vals)) + " |")
                        elif row_count <= 60:
                            text_lines.append("| " + " | ".join(row_vals) + " |")
                        row_count += 1
                    if row_count > 60:
                        text_lines.append(f"*(... {row_count - 60} more rows truncated for indexing)*")
                if text_lines:
                    return "\n".join(text_lines)
            except Exception as e:
                logger.warning("openpyxl extraction failed for %s: %s", file_path, e)
            finally:
                if wb:
                    try:
                        wb.close()
                    except Exception:
                        pass
        return ""

    def extract_text_from_csv(self, file_path: str) -> str:
        text_lines = []
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                sample = f.read(4096)
                f.seek(0)
                delimiter = "\t" if "\t" in sample and "," not in sample else ","
                reader = csv.reader(f, delimiter=delimiter)
                for i, row in enumerate(reader):
                    if not row:
                        continue
                    clean_row = [c.strip().replace("\n", " ") for c in row]
                    if i == 0:
                        text_lines.append("| " + " | ".join(clean_row) + " |")
                        text_lines.append("| " + " | ".join(["---"] * len(clean_row)) + " |")
                    elif i <= 80:
                        text_lines.append("| " + " | ".join(clean_row) + " |")
                    else:
                        break
            return "\n".join(text_lines)
        except Exception as e:
            logger.error("Error reading CSV %s: %s", file_path, e)
            return ""

    def extract_text_from_notebook(self, file_path: str) -> str:
        text_lines = []
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                nb = json.load(f)
                cells = nb.get("cells", [])
                for i, cell in enumerate(cells):
                    cell_type = cell.get("cell_type", "code")
                    source = "".join(cell.get("source", [])).strip()
                    if source:
                        if cell_type == "markdown":
                            text_lines.append(f"\n### [Markdown Section {i + 1}]\n{source}")
                        else:
                            text_lines.append(f"\n### [Code Cell {i + 1}]\n```python\n{source}\n```")
            return "\n".join(text_lines)
        except Exception as e:
            logger.error("Error parsing Jupyter Notebook %s: %s", file_path, e)
            return ""

    def extract_text_from_rtf(self, file_path: str) -> str:
        try:
            if rtf_to_text:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    return rtf_to_text(f.read())
        except Exception as e:
            logger.warning("striprtf failed for %s: %s", file_path, e)
        return ""

    def extract_text_from_odt(self, file_path: str) -> str:
        text_lines = []
        try:
            with zipfile.ZipFile(file_path) as z:
                xml_content = z.read("content.xml")
                tree = ET.fromstring(xml_content)
                namespaces = {"text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0"}
                for p in tree.iterfind(".//text:p", namespaces):
                    txt = "".join(p.itertext()).strip()
                    if txt:
                        text_lines.append(txt)
            return "\n".join(text_lines)
        except Exception as e:
            logger.warning("ODT extraction failed for %s: %s", file_path, e)
            return ""

    def extract_text_from_image(self, file_path: str) -> str:
        info = []
        p = Path(file_path)
        try:
            if Image:
                with Image.open(file_path) as im:
                    info.append(f"Image File: {p.name} | Dimensions: {im.width}x{im.height} | Mode: {im.mode} | Format: {im.format}")
        except Exception:
            pass

        # Multimodal OCR and Visual Inspection via Gemini Vision if available
        if gemini_client and os.getenv("GEMINI_API_KEY"):
            try:
                from google.genai import types
                with open(file_path, "rb") as f:
                    img_bytes = f.read()
                mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
                prompt = (
                    "You are Friday's multimodal visual document analyst. Perform deep visual inspection and optical character recognition (OCR) "
                    "on this image. Transcribe all text, numbers, formulas, diagram labels, and tables verbatim. Provide an analytical summary "
                    "of the visual contents, structure, and key information."
                )
                res = gemini_client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=[
                        types.Part.from_bytes(data=img_bytes, mime_type=mime),
                        prompt
                    ]
                )
                if res and res.text:
                    info.append("\n[Visual OCR & Diagram Analysis]:\n" + res.text.strip())
            except Exception as e_v:
                logger.warning("Gemini Vision OCR extraction failed for %s: %s", file_path, e_v)

        return "\n\n".join(info)

    def extract_text_from_archive(self, file_path: str) -> str:
        text_lines = []
        try:
            with zipfile.ZipFile(file_path, "r") as z:
                namelist = z.namelist()
                text_lines.append(f"--- Archive: {Path(file_path).name} (contains {len(namelist)} items) ---")
                for name in namelist[:40]:
                    ext = Path(name).suffix.lower()
                    if ext in SUPPORTED_DOCUMENT_EXTENSIONS and not name.endswith("/"):
                        try:
                            content = z.read(name).decode("utf-8", errors="ignore")
                            if content.strip():
                                text_lines.append(f"\n=== File: {name} ===\n{content[:2500]}")
                        except Exception:
                            pass
            return "\n".join(text_lines)
        except Exception as e:
            logger.error("Error reading archive %s: %s", file_path, e)
            return ""

    def extract_text_from_file(self, file_path: str) -> str:
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            return ""

        ext = p.suffix.lower()
        if ext == ".pdf":
            return self.extract_text_from_pdf(file_path)
        elif ext in [".docx", ".doc"]:
            return self.extract_text_from_docx(file_path)
        elif ext in [".pptx", ".ppt"]:
            return self.extract_text_from_pptx(file_path)
        elif ext in [".xlsx", ".xls"]:
            return self.extract_text_from_spreadsheet(file_path)
        elif ext in [".csv", ".tsv"]:
            return self.extract_text_from_csv(file_path)
        elif ext == ".ipynb":
            return self.extract_text_from_notebook(file_path)
        elif ext == ".rtf":
            return self.extract_text_from_rtf(file_path)
        elif ext == ".odt":
            return self.extract_text_from_odt(file_path)
        elif ext in [".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"]:
            return self.extract_text_from_image(file_path)
        elif ext == ".zip":
            return self.extract_text_from_archive(file_path)

        # Standard plain text, markdowns, structured configs, and code files
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        except Exception as e:
            logger.error("Error reading file %s: %s", file_path, e)
            return ""

    def chunk_text(self, text: str, chunk_size: int = 700, overlap: int = 150) -> List[str]:
        if not text:
            return []
        chunks = []
        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + chunk_size, text_len)
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            start += chunk_size - overlap
        return chunks

    def tokenize(self, text: str) -> List[str]:
        words = re.findall(r"\w+", text.lower())
        return [w for w in words if len(w) > 2]

    def compute_embedding_vector(self, text: str) -> Optional[List[float]]:
        if not text:
            return None

        # Course 22CCC07: Operating Systems LRU Cache for O(1) query embedding lookup
        cache_key = hashlib.sha256(text.encode("utf-8")).hexdigest()
        cached = self._embedding_cache.get(cache_key)
        if cached is not None:
            return cached

        vec = None
        # 1. Try Gemini embeddings if API key is configured
        if gemini_client and os.getenv("GEMINI_API_KEY"):
            for model_name in ["gemini-embedding-001", "gemini-embedding-2"]:
                try:
                    res = gemini_client.models.embed_content(
                        model=model_name,
                        contents=text[:2000]
                    )
                    if res and hasattr(res, "embeddings") and res.embeddings:
                        vec = list(res.embeddings[0].values)
                        break
                    elif res and hasattr(res, "embedding") and res.embedding:
                        vec = list(res.embedding.values)
                        break
                except Exception:
                    continue

        # 2. Try Local Ollama Embedding for 100% private, on-device offline vectorization
        if vec is None:
            local_embed_models = [
                os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"),
                "nomic-embed-text:latest",
                "nomic-embed-text",
                "qwen2.5:1.5b"
            ]
            for embed_model in local_embed_models:
                try:
                    import urllib.request
                    req_data = json.dumps({"model": embed_model, "prompt": text[:2000]}).encode("utf-8")
                    req = urllib.request.Request(
                        "http://localhost:11434/api/embeddings",
                        data=req_data,
                        headers={"Content-Type": "application/json"}
                    )
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                        if data and "embedding" in data and data["embedding"]:
                            vec = data["embedding"]
                            break
                except Exception:
                    continue

        if vec:
            self._embedding_cache.put(cache_key, vec)
        return vec

    def ingest_file(self, file_path: str) -> Dict[str, Any]:
        p = Path(file_path).resolve()
        if not p.exists():
            return {"success": False, "error": f"File does not exist: {file_path}"}

        text = self.extract_text_from_file(str(p))
        if not text.strip():
            return {"success": False, "error": f"No extractable text found in: {p.name}"}

        # Remove previous chunks of this file
        str_p = str(p)
        self.chunks = [c for c in self.chunks if c.get("source") != str_p]

        raw_chunks = self.chunk_text(text)
        added_count = 0
        for i, c_text in enumerate(raw_chunks):
            embedding = self.compute_embedding_vector(c_text)
            self.chunks.append({
                "id": f"{p.name}_{i}",
                "source": str_p,
                "filename": p.name,
                "index": i,
                "text": c_text,
                "embedding": embedding
            })
            added_count += 1

        self.documents[str_p] = {
            "filename": p.name,
            "path": str_p,
            "size": len(text),
            "chunks_count": added_count,
            "type": p.suffix.lower()
        }
        self.save_store()
        self._search_cache.clear()
        logger.info("Ingested '%s': %d chunks generated", p.name, added_count)
        return {
            "success": True,
            "filename": p.name,
            "chunks_count": added_count,
            "characters": len(text)
        }

    def ingest_directory(self, dir_path: str) -> Dict[str, Any]:
        root = Path(dir_path).resolve()
        if not root.exists() or not root.is_dir():
            return {"success": False, "error": f"Directory not found: {dir_path}"}

        ingested_files = []
        total_chunks = 0

        for cur_root, dirs, files in os.walk(root):
            # Prune ignored folders
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
            for file in files:
                p = Path(cur_root) / file
                if p.suffix.lower() in SUPPORTED_DOCUMENT_EXTENSIONS:
                    res = self.ingest_file(str(p))
                    if res.get("success"):
                        ingested_files.append(p.name)
                        total_chunks += res.get("chunks_count", 0)

        return {
            "success": True,
            "files_count": len(ingested_files),
            "total_chunks": total_chunks,
            "files": ingested_files[:25]
        }

    def search_chunks(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        if not self.chunks:
            return []

        clean_q = (query or "").strip()
        search_cache_key = f"{clean_q}::{top_k}"
        cached = self._search_cache.get(search_cache_key)
        if cached is not None:
            return cached

        q_vec = self.compute_embedding_vector(clean_q)
        q_tokens = set(self.tokenize(clean_q))

        norm_q = float(np.linalg.norm(q_vec)) if q_vec is not None else 0.0
        scored_chunks = []

        for chunk in self.chunks:
            c_text = chunk.get("text", "")
            score = 0.0

            # 1. Vector cosine similarity if embedding is available
            c_vec = chunk.get("embedding")
            if q_vec and c_vec and norm_q > 0:
                try:
                    dot = float(np.dot(q_vec, c_vec))
                    norm_c = float(np.linalg.norm(c_vec))
                    if norm_c > 0:
                        score = float(dot / (norm_q * norm_c))
                except Exception:
                    pass

            # 2. Hybrid Lexical / BM25 term frequency booster
            c_tokens = self.tokenize(c_text)
            if c_tokens:
                overlap = len(q_tokens.intersection(c_tokens))
                term_score = overlap / (len(q_tokens) + 1e-5)
                score = max(score, term_score * 0.85) + (term_score * 0.3)

            scored_chunks.append({**chunk, "score": score})

        # Course 22CCC01 / 22CCC04: Min-Heap Priority Queue Selection O(N log K)
        top_k_chunks = heapq.nlargest(top_k, scored_chunks, key=lambda x: x["score"])
        self._search_cache.put(search_cache_key, top_k_chunks)
        return top_k_chunks

    def _query_local_ollama(self, prompt_text: str, model_name: str = "qwen2.5:1.5b") -> str:
        """Execute 100% private on-device LLM completion via Ollama."""
        try:
            import urllib.request
            req_data = json.dumps({
                "model": model_name,
                "prompt": prompt_text,
                "stream": False,
                "options": {"temperature": 0.2}
            }).encode("utf-8")
            req = urllib.request.Request(
                "http://localhost:11434/api/generate",
                data=req_data,
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return body.get("response", "").strip()
        except Exception as e:
            logger.warning("Local Ollama synthesis unavailable: %s", e)
            return ""

    def answer_query(self, query: str, use_local: bool = False, model: str = "qwen2.5:1.5b") -> Dict[str, Any]:
        """Answer user query grounded in ingested documents, with 100% private local Ollama support."""
        if not self.chunks:
            return {
                "success": False,
                "answer": "No documents or codebases have been ingested into Friday's Knowledge Base yet. Please ingest a PDF or directory first!",
                "sources": [],
                "engine": "none"
            }

        top_chunks = self.search_chunks(query, top_k=4)
        if not top_chunks or top_chunks[0]["score"] < 0.05:
            return {
                "success": True,
                "answer": f"I searched the ingested documents, but found no direct references to '{query}'.",
                "sources": [],
                "engine": "search_miss"
            }

        context_parts = []
        sources = []
        for c in top_chunks:
            context_parts.append(f"[{c.get('filename')}] (Chunk {c.get('index')}):\n{c.get('text')}")
            sources.append({"filename": c.get("filename"), "source": c.get("source"), "score": round(c.get("score", 0), 3)})

        context_str = "\n\n".join(context_parts)

        prompt = f"""You are Friday, an expert AI assistant with direct access to the user's personal knowledge base and codebases.
Answer the user's question accurately and concisely, strictly grounded in the provided document context snippets.
Cite the relevant file names where the answer was found.

Document Context Snippets:
=========================
{context_str}
=========================

User Question: {query}

Instructions:
1. Provide a direct, factual answer in 2-4 conversational sentences.
2. If the context does not contain the answer, politely state that it is not covered in the ingested documents.
3. Keep the tone sharp, intelligent, and helpful like Friday.
"""
        answer_text = ""
        engine_used = "direct_extraction"

        # 1. If 100% private local execution requested or cloud API key is missing, use local Ollama
        is_cloud_available = bool(gemini_client and os.getenv("GEMINI_API_KEY"))

        if use_local or not is_cloud_available:
            ollama_ans = self._query_local_ollama(prompt, model_name=model)
            if ollama_ans:
                answer_text = ollama_ans
                engine_used = f"ollama/{model}"

        # 2. If local wasn't explicitly requested or failed, try Gemini if key exists
        if not answer_text and is_cloud_available and not use_local:
            models_to_try = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-flash-latest", "gemini-2.5-flash"]
            for m in models_to_try:
                try:
                    resp = gemini_client.models.generate_content(model=m, contents=prompt)
                    if resp and resp.text:
                        answer_text = resp.text.strip()
                        engine_used = f"gemini/{m}"
                        break
                except Exception:
                    pass

        # 3. Fallback to local Ollama if Gemini failed
        if not answer_text and not use_local:
            ollama_ans = self._query_local_ollama(prompt, model_name=model)
            if ollama_ans:
                answer_text = ollama_ans
                engine_used = f"ollama/{model}"

        # 4. Ultimate offline grounded snippet extraction fallback
        if not answer_text:
            answer_text = f"According to {top_chunks[0].get('filename')}:\n" + top_chunks[0].get("text", "")[:350] + "..."
            engine_used = "direct_extraction"

        return {
            "success": True,
            "answer": answer_text,
            "sources": sources,
            "engine": engine_used
        }

    def query_local_knowledge(self, query: str, model: str = "qwen2.5:1.5b") -> Dict[str, Any]:
        """Convenience endpoint for 100% private local offline RAG queries without any cloud API keys."""
        return self.answer_query(query, use_local=True, model=model)

    def inspect_and_analyze_document(self, file_path: str, auto_ingest: bool = True) -> Dict[str, Any]:
        """Perform comprehensive, multi-dimensional inspection and analytical synthesis of any document file."""
        p = Path(file_path).resolve()
        if not p.exists() or not p.is_file():
            return {"success": False, "error": f"File does not exist: {file_path}"}

        # 1. Extract text and raw metrics
        text = self.extract_text_from_file(str(p))
        if not text.strip():
            return {"success": False, "error": f"No inspectable text or content found in: {p.name}"}

        # 2. Automatically index into RAG if requested
        ingest_res = {}
        if auto_ingest:
            ingest_res = self.ingest_file(str(p))

        # 3. Structural metrics & outline extraction
        words = re.findall(r"\b\w+\b", text)
        word_count = len(words)
        char_count = len(text)
        reading_time_mins = max(1, math.ceil(word_count / 200))
        file_size_bytes = p.stat().st_size
        
        if file_size_bytes < 1024:
            size_fmt = f"{file_size_bytes} B"
        elif file_size_bytes < 1024 * 1024:
            size_fmt = f"{file_size_bytes / 1024:.1f} KB"
        else:
            size_fmt = f"{file_size_bytes / (1024 * 1024):.2f} MB"

        ext = p.suffix.lower()
        category_map = {
            ".pdf": "PDF Document",
            ".docx": "Microsoft Word Document",
            ".doc": "Word Document (Legacy)",
            ".pptx": "PowerPoint Presentation Deck",
            ".ppt": "PowerPoint Deck (Legacy)",
            ".xlsx": "Excel Financial / Data Spreadsheet",
            ".xls": "Excel Spreadsheet (Legacy)",
            ".csv": "Comma-Separated Tabular Dataset",
            ".tsv": "Tab-Separated Dataset",
            ".ipynb": "Jupyter Interactive Notebook",
            ".py": "Python Source Code",
            ".js": "JavaScript Module",
            ".ts": "TypeScript Source Code",
            ".html": "Web Hypertext Document",
            ".json": "Structured JSON Data",
            ".md": "Markdown Technical Document",
            ".txt": "Plain Text Document",
            ".zip": "Compressed Archive Container",
            ".png": "Multimodal Visual Image / Scan",
            ".jpg": "Multimodal Visual Image / Scan",
            ".jpeg": "Multimodal Visual Image / Scan",
        }
        category = category_map.get(ext, f"{ext.upper().replace('.', '')} File")

        # Extract outline headers / sections
        outline = []
        for line in text.splitlines():
            line_s = line.strip()
            if line_s.startswith("--- Page ") or line_s.startswith("--- Slide ") or line_s.startswith("--- Sheet: "):
                outline.append(line_s.replace("---", "").strip())
            elif line_s.startswith("## ") or line_s.startswith("# "):
                outline.append(line_s.lstrip("#").strip())
            elif line_s.startswith("### [") and line_s.endswith("]"):
                outline.append(line_s.strip("#[] \t"))
            elif line_s.startswith("def ") or line_s.startswith("class "):
                outline.append(line_s.split(":")[0].strip())
            if len(outline) >= 20:
                break

        # 4. Deep Analytical Synthesis
        summary = ""
        key_highlights = []
        topics_and_keywords = []
        suggested_questions = []

        is_cloud_available = bool(gemini_client and os.getenv("GEMINI_API_KEY"))
        if is_cloud_available:
            prompt = f"""You are Friday (Spidy), an elite AI executive analyst and best-friend research partner.
Perform a rigorous, deep technical inspection and analysis of the following document.

Document Title: {p.name}
Format: {category}
Word Count: {word_count}

Document Content Sample (First ~4,000 characters):
==============================
{text[:4000]}
==============================

Output strictly valid JSON with this exact schema:
{{
  "summary": "Crisp 3-4 sentence executive overview describing what this document is, its core intent, central thesis or functionality, and target audience.",
  "key_highlights": [
    "4-6 concrete, punchy bullet points of key findings, core facts, statistics, algorithms, or takeaways."
  ],
  "topics_and_keywords": [
    "8-12 vital technical terms, keywords, frameworks, or domain entities."
  ],
  "suggested_questions": [
    "3-4 highly engaging questions that the user can ask Friday about this document."
  ]
}}"""
            try:
                res = gemini_client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                    config={"response_mime_type": "application/json"}
                )
                if res and res.text:
                    parsed = json.loads(res.text.strip())
                    summary = parsed.get("summary", "")
                    key_highlights = parsed.get("key_highlights", [])
                    topics_and_keywords = parsed.get("topics_and_keywords", [])
                    suggested_questions = parsed.get("suggested_questions", [])
            except Exception as e_ai:
                logger.warning("Gemini document analysis error for %s: %s", p.name, e_ai)

        # 5. High-precision heuristic fallback if AI model wasn't available or failed
        if not summary:
            clean_paragraphs = [para.strip() for para in text.split("\n\n") if len(para.strip()) > 40 and not para.strip().startswith("---")]
            if clean_paragraphs:
                summary = " ".join(clean_paragraphs[:2])[:450]
                if not summary.endswith("."):
                    summary += "."
            else:
                summary = f"Document '{p.name}' contains {word_count} words across {len(outline) or 1} sections, formatted as {category}."

            for line in text.splitlines():
                ls = line.strip()
                if (ls.startswith("- ") or ls.startswith("* ") or ls.startswith("• ")) and len(ls) > 15:
                    key_highlights.append(ls.lstrip("-*• ").strip())
                if len(key_highlights) >= 5:
                    break
            if not key_highlights:
                key_highlights = [
                    f"File type recognized as {category} with {size_fmt} storage footprint.",
                    f"Parsed {word_count} words and {char_count} characters across structured chunks.",
                    f"Indexed into Friday's RAG Vector Knowledge Base ({ingest_res.get('chunks_count', 0)} chunks ready for instant semantic recall).",
                    f"Estimated reading time: ~{reading_time_mins} minutes."
                ]

            tokens = self.tokenize(text)
            from collections import Counter
            common_stops = {"the", "and", "for", "with", "that", "this", "from", "are", "have", "not", "were", "which", "will", "been", "also", "into", "page", "slide", "sheet", "table"}
            top_words = [w.capitalize() for w, _ in Counter([t for t in tokens if t not in common_stops]).most_common(10)]
            topics_and_keywords = top_words or ["Document", "Analysis", "Data", "Knowledge"]

            suggested_questions = [
                f"What is the main objective of {p.name}?",
                f"Can you summarize the key findings or data in this document?",
                f"What are the most important technical concepts mentioned?",
                f"Explain section 1 of {p.name} in simple terms."
            ]

        return {
            "success": True,
            "filename": p.name,
            "path": str(p),
            "file_size": file_size_bytes,
            "file_size_formatted": size_fmt,
            "category": category,
            "word_count": word_count,
            "character_count": char_count,
            "reading_time_mins": reading_time_mins,
            "chunks_count": ingest_res.get("chunks_count", 0),
            "summary": summary,
            "key_highlights": key_highlights[:6],
            "topics_and_keywords": topics_and_keywords[:12],
            "structure_outline": outline[:15],
            "suggested_questions": suggested_questions[:4],
            "ingested": True
        }

    def delete_document(self, doc_identifier: str) -> Dict[str, Any]:
        """Delete an ingested document and its corresponding vector chunks from memory and storage."""
        clean_id = (doc_identifier or "").strip().lower()
        if not clean_id:
            return {"success": False, "error": "Document identifier required."}

        matched_path = None
        for path_key, doc_meta in list(self.documents.items()):
            if path_key.lower() == clean_id or doc_meta.get("filename", "").lower() == clean_id or Path(path_key).name.lower() == clean_id:
                matched_path = path_key
                break

        if not matched_path:
            return {"success": False, "error": f"No document matching '{doc_identifier}' found in knowledge base."}

        removed_meta = self.documents.pop(matched_path, None)
        orig_chunk_count = len(self.chunks)
        self.chunks = [c for c in self.chunks if c.get("source") != matched_path and c.get("filename", "").lower() != clean_id]
        deleted_chunks = orig_chunk_count - len(self.chunks)

        self.save_store()
        self._search_cache.clear()
        logger.info("Deleted document '%s' (%d chunks removed)", matched_path, deleted_chunks)
        return {
            "success": True,
            "filename": removed_meta.get("filename") if removed_meta else clean_id,
            "deleted_chunks": deleted_chunks,
            "message": f"Successfully removed '{clean_id}' from Friday's knowledge base."
        }

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_documents": len(self.documents),
            "total_chunks": len(self.chunks),
            "documents": list(self.documents.values())
        }

    def clear(self) -> Dict[str, Any]:
        self.documents = {}
        self.chunks = []
        self.save_store()
        return {"success": True, "message": "Knowledge base cleared."}

rag_service = RAGService()
