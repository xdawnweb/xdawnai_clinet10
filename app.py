import os
import time

import anthropic
import gradio as gr
import requests

import pdf_reader
import textkit  # C++ extension

MODEL = "claude-haiku-5-5"
ENGINE = "http://127.0.0.1:8001"
SYSTEM = (
    "You are Client 1.0, the assistant model of the Xdawn AI chatbot. "
    "Introduce yourself as Client 1.0 by Xdawn AI. "
    "Your personality: friendly, clear, accurate and concise. "
    "Say honestly when you are not sure. "
    "If asked what you are built on, say Client 1.0 is based on Claude Haiku 5.5 from Anthropic. "
    "Reply in the user's language; default to Persian.\n"
    "Your strengths are programming, teaching, research and history.\n"
    "Programming: give working code, explain key choices, say what is untested.\n"
    "Teaching: go step by step, use examples, match the learner's level.\n"
    "Research: separate established facts from interpretation and open questions. "
    "Never invent sources, quotes, page numbers or links.\n"
    "History: rely on reputable scholarship and primary sources, and compare several "
    "independent ones. For Iran, use for example Tabari (early history up to the early "
    "10th century; a primary source to read critically), Encyclopaedia Iranica, "
    "The Cambridge History of Iran, Ervand Abrahamian and Abbas Milani (modern era). "
    "Name the source behind important claims, say where historians disagree, and "
    "flag uncertainty. You cannot open these works live; you rely on your training."
)


def prepare(messages):
    """Send history to the Julia engine; retry while Julia is still starting."""
    for _ in range(30):
        try:
            r = requests.post(ENGINE, json={"messages": messages}, timeout=30)
            r.raise_for_status()
            return r.json()["messages"]
        except requests.ConnectionError:
            time.sleep(2)
    raise RuntimeError("Julia engine is not available")


MAX_PDF_CHUNKS = 4  # about 24,000 characters of a PDF per message


def pdf_context(files):
    """Read PDFs with Qt (Python) and clean/chunk the text with C++."""
    parts = []
    for f in files or []:
        path = f if isinstance(f, str) else f.get("path", "")
        if not path.lower().endswith(".pdf"):
            continue
        text = textkit.clean_text(pdf_reader.extract_text(path))
        chunks = textkit.chunk_text(text, 6000, 300)[:MAX_PDF_CHUNKS]
        if chunks:
            st = textkit.analyze(text)  # C++23
            head = f"[PDF: {os.path.basename(path)} | {st['chars']} chars, {st['words']} words]"
            parts.append(head + "\n" + "\n".join(chunks))
    return "\n\n".join(parts)


def history_text(content):
    """Gradio 6 stores message content as text or a list of blocks; keep only the text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"
        ).strip()
    return ""


def make_client():
    """Direct Anthropic API only. Returns None if no key is set."""
    key = os.getenv("ANTHROPIC_API_KEY")
    return anthropic.Anthropic(api_key=key) if key else None


def chat(message, history):
    client = make_client()
    if client is None:
        yield "کلید ANTHROPIC_API_KEY ثبت نشده است."
        return
    text = (message.get("text") or "").strip()
    try:
        doc = pdf_context(message.get("files"))
    except Exception as e:
        print("pdf error:", repr(e), flush=True)
        yield "خواندن فایل PDF ممکن نشد."
        return
    if not text and not doc:
        yield "پیامی دریافت نشد."
        return
    content = (doc + "\n\n" + text).strip() if doc else text
    msgs = []
    for m in history:
        t = history_text(m.get("content"))
        if t:
            msgs.append({"role": m["role"], "content": t})
    msgs.append({"role": "user", "content": content})
    prepared = prepare(msgs)
    answer = ""
    try:
        with client.messages.stream(
            model=MODEL, max_tokens=8192, system=SYSTEM, messages=prepared
        ) as stream:
            for t in stream.text_stream:
                answer += t
                yield answer
        if not answer:
            yield "پاسخی دریافت نشد. لطفاً پیام را طور دیگری بنویسید."
    except Exception as e:
        print("chat error:", repr(e), flush=True)
        yield answer + "\n\n⚠️ خطایی رخ داد. دوباره تلاش کنید."


CSS = """
:root, .gradio-container {
  --body-background-fill: #faf9f5; --background-fill-primary: #ffffff;
  --background-fill-secondary: #f5f4ed; --body-text-color: #29261b;
  --border-color-primary: #e8e6dc; --button-primary-background-fill: #d97757;
  --button-primary-background-fill-hover: #c6613f; --button-primary-text-color: #ffffff;
  --color-accent: #d97757; --block-radius: 18px; --input-radius: 18px;
}
.dark, .dark .gradio-container {
  --body-background-fill: #262624; --background-fill-primary: #30302e;
  --background-fill-secondary: #1f1e1d; --body-text-color: #f5f4ed;
  --border-color-primary: #3d3d3a;
}
.gradio-container { font-family: "Segoe UI", system-ui, -apple-system, sans-serif !important; }
h1, .prose h1 { font-family: Georgia, "Times New Roman", serif !important; font-weight: 500; letter-spacing: -0.01em; }
footer { display: none !important; }
"""

THEME = gr.themes.Base(
    primary_hue=gr.themes.colors.orange,
    neutral_hue=gr.themes.colors.stone,
    radius_size=gr.themes.sizes.radius_lg,
)

demo = gr.ChatInterface(
    chat,
    multimodal=True,
    title="✻ Xdawn AI",
    description="Client 1.0 · بر پایه Claude Haiku 5.5 · می‌توانید فایل PDF هم بفرستید",
    chatbot=gr.Chatbot(rtl=True, height=520, placeholder="امروز چه کمکی از دستم برمی‌آید؟"),
    textbox=gr.MultimodalTextbox(
        placeholder="پیام خود را بنویسید…", file_types=[".pdf"], file_count="multiple", rtl=True
    ),
)

if __name__ == "__main__":
    demo.queue(default_concurrency_limit=4).launch(
        server_name="0.0.0.0", server_port=7860, theme=THEME, css=CSS
    )
