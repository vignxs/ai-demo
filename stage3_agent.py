import json
import os
import time
from pathlib import Path

import streamlit as st
from expenses import SAMPLE, calculate_savings

MODEL = os.environ.get("OPENAI_MODEL", "gpt-4.1-mini")
HERE = Path(__file__).parent
REPLAY = HERE / "replay.json"
PROMPT = "Analyze my monthly expenses and tell me how I can save ₹5,000 more every month."

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_expenses",
            "description": "Read the user's monthly salary and expenses by category, in rupees.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_savings",
            "description": "Calculate total expenses and monthly savings. Always use this for numbers, never do the maths yourself.",
            "parameters": {
                "type": "object",
                "properties": {k: {"type": "number"} for k in ["salary", "rent", "food", "emi", "other"]},
                "required": ["salary", "rent", "food", "emi", "other"],
            },
        },
    },
]
SYSTEM = (
    "You are a friendly personal finance assistant for an Indian user. Use read_expenses to see the data, "
    "and calculate_savings for every number. Propose realistic cuts, then call calculate_savings again with "
    "the reduced values to check the new savings. The cuts must add up to the full amount the user asked for: after calling calculate_savings with the reduced values, check that extra_saved_vs_current is at least the target, and if it falls short, cut more from food and other and calculate again. Rent and EMI are fixed, so only suggest cuts to food and other expenses. Reply in short, simple English: one sentence, then a markdown table with columns Category, Now, Suggested, Saving, then the new monthly savings. Do not end with a question."
)


def load_key():
    if os.environ.get("OPENAI_API_KEY"):
        return
    env = HERE / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("OPENAI_API_KEY="):
                os.environ["OPENAI_API_KEY"] = line.split("=", 1)[1].strip().strip('"')
                return
    try:  # Streamlit Cloud keeps the key in its Secrets settings
        key = st.secrets["OPENAI_API_KEY"]
        if key:
            os.environ["OPENAI_API_KEY"] = str(key).strip()
    except Exception:
        pass


def run_tool(name, args):
    if name == "read_expenses":
        return SAMPLE
    if name == "calculate_savings":
        return calculate_savings(**args)
    return {"error": "unknown tool"}


def chat(messages):
    """Call the OpenAI API with plain urllib (no openai/pydantic package needed)."""
    import urllib.request

    body = json.dumps({"model": MODEL, "messages": messages, "tools": TOOLS}).encode()
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["choices"][0]["message"]


def run_agent(question):
    """Returns (steps, answer). steps is a list of (label, detail)."""
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    steps = []
    for _ in range(8):
        msg = chat(messages)
        calls = msg.get("tool_calls")
        if not calls:
            return steps, msg.get("content") or ""
        messages.append(msg)
        for call in calls:
            name = call["function"]["name"]
            args = json.loads(call["function"].get("arguments") or "{}")
            out = run_tool(name, args)
            steps.append((f"Called {name}()", json.dumps({"input": args, "output": out}, ensure_ascii=False)))
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(out)})
    return steps, "Stopped after too many steps."


st.set_page_config(page_title="AI Expense Assistant", page_icon="🤖")
st.title("AI Expense Assistant")
load_key()

replay = st.sidebar.toggle("Replay saved run (no internet needed)", value=False)
if st.sidebar.button("Forget saved run") and REPLAY.exists():
    REPLAY.unlink()

question = st.chat_input("Ask about your expenses") or None
st.caption("Try: " + PROMPT)
if st.button("Use the demo question"):
    question = PROMPT

if question:
    st.chat_message("user").write(question)
    with st.chat_message("assistant"):
        if replay:
            if not REPLAY.exists():
                st.error("No saved run yet. Run once live first.")
                st.stop()
            saved = json.loads(REPLAY.read_text(encoding="utf-8"))
            steps, answer = saved["steps"], saved["answer"]
            with st.status("Working...", expanded=True) as s:
                for label, detail in steps:
                    time.sleep(1.2)
                    st.write(f"✅ {label}")
                s.update(label="Done", state="complete")
        else:
            if not os.environ.get("OPENAI_API_KEY"):
                try:
                    seen = list(st.secrets.keys())
                except Exception as e:
                    seen = f"could not read secrets ({type(e).__name__})"
                st.error("Add OPENAI_API_KEY to the app's Secrets (or to ai-demo/.env on your laptop).")
                st.caption(f"Secret names this app can see: {seen}")
                st.stop()
            with st.status("Working...", expanded=True) as s:
                steps, answer = run_agent(question)
                for label, detail in steps:
                    st.write(f"✅ {label}")
                    st.caption(detail)
                s.update(label="Done", state="complete")
            REPLAY.write_text(json.dumps({"steps": steps, "answer": answer}, ensure_ascii=False), encoding="utf-8")
        st.markdown(answer)
