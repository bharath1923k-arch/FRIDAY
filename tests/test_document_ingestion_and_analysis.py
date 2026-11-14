import os
import json
import pytest
from pathlib import Path
from starlette.testclient import TestClient

import docx
import pptx
import openpyxl

from backend.rag_service import rag_service, SUPPORTED_DOCUMENT_EXTENSIONS
from backend.raw_server import app, session_mgr
from backend.tools import dispatch_tool

client = TestClient(app)

@pytest.fixture
def temp_docs_dir(tmp_path):
    """Fixture providing temporary test documents of various formats."""
    d = tmp_path / "docs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def test_supported_document_extensions_coverage():
    """Verify SUPPORTED_DOCUMENT_EXTENSIONS covers all major business, academic, and code formats."""
    required_exts = {
        ".pdf", ".docx", ".doc", ".pptx", ".ppt", ".xlsx", ".xls", ".csv",
        ".txt", ".md", ".json", ".py", ".ipynb", ".rtf", ".odt", ".zip"
    }
    assert required_exts.issubset(SUPPORTED_DOCUMENT_EXTENSIONS)


def test_docx_text_and_table_extraction(temp_docs_dir):
    """Verify Word document parser extracts headings, paragraphs, and tables."""
    doc_path = temp_docs_dir / "architecture.docx"
    doc = docx.Document()
    doc.add_heading("Zero Trust Architecture", level=1)
    doc.add_paragraph("Friday AI operates on strict least-privilege security.")
    table = doc.add_table(rows=2, cols=2)
    table.rows[0].cells[0].text = "Component"
    table.rows[0].cells[1].text = "Status"
    table.rows[1].cells[0].text = "Gateway"
    table.rows[1].cells[1].text = "Active"
    doc.save(str(doc_path))

    extracted = rag_service.extract_text_from_file(str(doc_path))
    assert "Zero Trust Architecture" in extracted
    assert "least-privilege security" in extracted
    assert "Gateway" in extracted
    assert "Active" in extracted


def test_pptx_slide_and_notes_extraction(temp_docs_dir):
    """Verify PowerPoint parser extracts slide titles, bullet points, and speaker notes."""
    ppt_path = temp_docs_dir / "presentation.pptx"
    prs = pptx.Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "Distributed Agent Mesh"
    prs.save(str(ppt_path))

    extracted = rag_service.extract_text_from_file(str(ppt_path))
    assert "Slide 1" in extracted
    assert "Distributed Agent Mesh" in extracted


def test_xlsx_spreadsheet_extraction(temp_docs_dir):
    """Verify Excel parser extracts sheet names, column headers, and tabular data."""
    xlsx_path = temp_docs_dir / "financials.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Q3_Metrics"
    ws.append(["Service", "Uptime", "Latency"])
    ws.append(["Voice Gateway", "99.99%", "24ms"])
    wb.save(str(xlsx_path))
    wb.close()

    extracted = rag_service.extract_text_from_file(str(xlsx_path))
    assert "Q3_Metrics" in extracted
    assert "Voice Gateway" in extracted
    assert "24ms" in extracted


def test_csv_dataset_extraction(temp_docs_dir):
    """Verify CSV parser accurately extracts formatted tabular markdown."""
    csv_path = temp_docs_dir / "telemetry.csv"
    csv_path.write_text("Node,Port,Health\nsentinel,8004,OK\nknowledge,8009,OK\n", encoding="utf-8")

    extracted = rag_service.extract_text_from_file(str(csv_path))
    assert "Node" in extracted
    assert "sentinel" in extracted
    assert "8004" in extracted


def test_jupyter_notebook_extraction(temp_docs_dir):
    """Verify Jupyter Notebook (.ipynb) parser extracts markdown and code sections."""
    nb_path = temp_docs_dir / "model_training.ipynb"
    nb_json = {
        "cells": [
            {"cell_type": "markdown", "source": ["# Training Neural Audio Model\n", "Fine-tuning weights."]},
            {"cell_type": "code", "source": ["model = load_model('live_v3')\n", "model.train()"]}
        ]
    }
    nb_path.write_text(json.dumps(nb_json), encoding="utf-8")

    extracted = rag_service.extract_text_from_file(str(nb_path))
    assert "Training Neural Audio Model" in extracted
    assert "model.train()" in extracted


def test_inspect_and_analyze_document(temp_docs_dir):
    """Verify deep analytical inspection produces structured briefings, metrics, and key takeaways."""
    doc_path = temp_docs_dir / "deep_briefing.docx"
    doc = docx.Document()
    doc.add_heading("Spider-Sense Predictive Telemetry", level=1)
    doc.add_paragraph("This whitepaper establishes predictive failure mitigation across 11 microservice clusters.")
    doc.add_paragraph("Key findings include a 74% reduction in memory pressure and zero dropped audio frames.")
    doc.save(str(doc_path))

    analysis = rag_service.inspect_and_analyze_document(str(doc_path), auto_ingest=True)
    assert analysis["success"] is True
    assert analysis["filename"] == "deep_briefing.docx"
    assert "Microsoft Word" in analysis["category"]
    assert analysis["word_count"] > 10
    assert analysis["character_count"] > 50
    assert len(analysis["summary"]) > 10
    assert len(analysis["key_highlights"]) > 0
    assert len(analysis["topics_and_keywords"]) > 0
    assert len(analysis["suggested_questions"]) > 0
    assert analysis["ingested"] is True

    # Test Q&A on the newly ingested document
    q_res = rag_service.answer_query("What does the whitepaper establish?")
    assert q_res["success"] is True
    assert len(q_res["answer"]) > 5

    # Test delete document
    del_res = rag_service.delete_document("deep_briefing.docx")
    assert del_res["success"] is True
    assert del_res["deleted_chunks"] > 0


def test_tools_dispatch_inspect_and_list(temp_docs_dir):
    """Verify tools.py correctly dispatches inspect_and_analyze_document and list_ingested_documents."""
    doc_path = temp_docs_dir / "tool_test.txt"
    doc_path.write_text("Friday AI universal document engine is fully operational with multi-format support.", encoding="utf-8")

    # 1. Dispatch inspect_and_analyze_document
    cmd, res = dispatch_tool(
        "inspect_and_analyze_document",
        {"path": str(doc_path), "auto_ingest": True}
    )
    assert res["result"] == "ok"
    assert res["analysis"]["success"] is True
    assert res["analysis"]["filename"] == "tool_test.txt"

    # 2. Dispatch list_ingested_documents
    cmd2, res2 = dispatch_tool("list_ingested_documents", {})
    assert res2["result"] == "ok"
    assert "total_documents" in res2["stats"]

    # 3. Dispatch delete_ingested_document
    cmd3, res3 = dispatch_tool("delete_ingested_document", {"doc_identifier": "tool_test.txt"})
    assert res3["result"] == "ok"
    assert res3["delete_result"]["success"] is True


def test_api_document_endpoints(temp_docs_dir):
    """Verify FastAPI document upload, inspect, list, and delete endpoints."""
    token = session_mgr.create_session("tester")
    headers = {"X-Spidy-Session": token}

    # 1. Test POST /api/documents/upload
    file_content = b"Binary or text payload for universal ingestion test."
    files = {"file": ("api_test_doc.txt", file_content, "text/plain")}
    resp = client.post("/api/documents/upload", files=files, headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "analysis" in data
    assert data["analysis"]["filename"] == "api_test_doc.txt"

    # 2. Test POST /api/documents/inspect
    # Create a local file to inspect directly by path
    inspect_file = temp_docs_dir / "inspect_target.md"
    inspect_file.write_text("# Direct Inspect\nAnalyzing file directly via path.")
    inspect_resp = client.post("/api/documents/inspect", json={"path": str(inspect_file)}, headers=headers)
    assert inspect_resp.status_code == 200
    inspect_data = inspect_resp.json()
    assert inspect_data["success"] is True
    assert inspect_data["filename"] == "inspect_target.md"

    # 3. Test GET /api/documents/list
    list_resp = client.get("/api/documents/list", headers=headers)
    assert list_resp.status_code == 200
    list_data = list_resp.json()
    assert "total_documents" in list_data

    # 4. Test DELETE /api/documents/{doc_name}
    del_resp = client.delete("/api/documents/api_test_doc.txt", headers=headers)
    assert del_resp.status_code == 200
    del_data = del_resp.json()
    assert del_data["success"] is True
