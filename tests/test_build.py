import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_cpp_textkit():
    import textkit

    assert textkit.clean_text("  سلام   دنیا \n x ") == "سلام دنیا x"
    chunks = textkit.chunk_text("سلام دنیا " * 50, 100, 20)
    assert len(chunks) > 1
    for c in chunks:
        c.encode("utf-8")  # no broken characters


def test_pdf_reader_and_pipeline(tmp_path):
    from reportlab.pdfgen import canvas

    import app

    pdf = tmp_path / "t.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(72, 720, "Hello Xdawn PDF test")
    c.save()
    assert "Hello Xdawn PDF test" in app.pdf_context([str(pdf)])


def test_ui_builds():
    import app

    assert app.demo is not None
    assert app.MODEL == "claude-haiku-5-5"


@pytest.mark.skipif(shutil.which("julia") is None, reason="Julia is not installed")
def test_julia_engine():
    proc = subprocess.Popen(["julia", os.path.join(ROOT, "engine.jl")])
    try:
        body = json.dumps({"messages": [
            {"role": "assistant", "content": "hi"},
            {"role": "user", "content": "  hello  "},
        ]}).encode()
        for _ in range(90):  # wait for Julia to start
            try:
                req = urllib.request.Request("http://127.0.0.1:8001", data=body)
                out = json.load(urllib.request.urlopen(req, timeout=5))
                break
            except Exception:
                time.sleep(2)
        else:
            pytest.fail("Julia engine did not start")
        # leading assistant message dropped, text stripped
        assert out["messages"] == [{"role": "user", "content": "hello"}]
    finally:
        proc.terminate()


@pytest.mark.skipif(not os.getenv("ANTHROPIC_API_KEY"), reason="no API key set")
def test_claude_haiku_call():
    import anthropic

    r = anthropic.Anthropic().messages.create(
        model="claude-haiku-5-5", max_tokens=50,
        messages=[{"role": "user", "content": "Say OK"}],
    )
    assert r.content


def test_history_text():
    import app

    assert app.history_text("hi") == "hi"
    assert app.history_text([{"type": "text", "text": "a"}, {"type": "file", "path": "x"}]) == "a"
    assert app.history_text({"path": "x.pdf"}) == ""
