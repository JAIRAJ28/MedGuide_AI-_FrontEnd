# app/streamlit_app.py
# Beautiful, compact, responsive MedGuide AI UI
# ✅ Handles FALLBACK state: shows follow-up questions + "Continue" to re-call API with enriched context
from __future__ import annotations
import html
import json
from typing import Any, Dict, List, Optional
import requests
import streamlit as st
API_URL = "https://medguide-ai-api.onrender.com/api/ask"
# ---------------------- Page ----------------------
st.set_page_config(
    page_title="MedGuide AI",
    page_icon="🩺",
    layout="wide",
)
# ---------------------- CSS (Modern Medical UI) ----------------------
st.markdown(
    """
<style>
/* Layout */
.block-container{ max-width:1180px; padding-top:0.9rem; padding-bottom:1.3rem; }
@media (max-width: 900px){
  .block-container{ padding-left: 1rem; padding-right: 1rem; }
}

/* Hide Streamlit chrome */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header { visibility: hidden; }

/* Sticky header */
.topbar{
  position: sticky; top: 0; z-index: 999;
  background: rgba(10, 14, 22, 0.72);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(255,255,255,0.10);
  border-radius: 18px;
  padding: 0.9rem 1rem;
  margin-bottom: 0.9rem;
}
.row{ display:flex; align-items:center; justify-content:space-between; gap: 1rem; flex-wrap:wrap; }
.brand{ display:flex; align-items:center; gap: 0.75rem; }
.badges{ display:flex; gap: 0.55rem; flex-wrap:wrap; align-items:center; }
.logo{
  width: 42px; height: 42px; border-radius: 14px;
  display:flex; align-items:center; justify-content:center;
  background: radial-gradient(circle at 30% 30%, rgba(14,165,160,0.95), rgba(37,99,235,0.55));
  box-shadow: 0 10px 26px rgba(0,0,0,0.35);
  font-size: 20px;
}
.h-title{ font-weight: 850; font-size: 1.22rem; line-height: 1.1; letter-spacing: -0.02em; }
.h-sub{ color: rgba(255,255,255,0.64); font-size: 0.9rem; margin-top: 0.12rem; }

.badge{
  display:inline-flex; align-items:center; gap: 0.45rem;
  border: 1px solid rgba(255,255,255,0.14);
  background: rgba(255,255,255,0.06);
  border-radius: 999px;
  padding: 0.28rem 0.62rem;
  font-size: 0.82rem;
}
.dot{
  width: 8px; height: 8px; border-radius: 99px;
  box-shadow: 0 0 0 4px rgba(34,197,94,0.15);
}

/* Cards */
.card{
  border: 1px solid rgba(255,255,255,0.12);
  background: rgba(255,255,255,0.04);
  border-radius: 18px;
  padding: 0.9rem 0.95rem;
}
.card.tight{ padding: 0.75rem 0.85rem; }
.ctitle{ font-weight: 850; font-size: 0.98rem; margin-bottom: 0.45rem; letter-spacing: -0.01em; }
.csub{ color: rgba(255,255,255,0.64); font-size: 0.88rem; margin-bottom: 0.7rem; }
hr{ border: none; height: 1px; background: rgba(255,255,255,0.10); margin: 0.75rem 0; }

/* Chips */
.chips{ display:flex; flex-wrap:wrap; gap: 0.45rem; }
.chip{
  display:inline-flex; align-items:center; gap: 0.4rem;
  padding: 0.26rem 0.6rem;
  border-radius: 999px;
  border: 1px solid rgba(255,255,255,0.14);
  background: rgba(255,255,255,0.06);
  font-size: 0.82rem;
}
.chip b{ font-weight: 750; }

/* KV */
.kvgrid{ display:grid; grid-template-columns: 1fr 1fr; gap: 0.6rem; }
@media (max-width: 900px){ .kvgrid{ grid-template-columns: 1fr; } }
.kv{
  border: 1px solid rgba(255,255,255,0.10);
  background: rgba(255,255,255,0.03);
  border-radius: 14px;
  padding: 0.6rem 0.65rem;
}
.k{ color: rgba(255,255,255,0.62); font-size: 0.78rem; }
.v{ font-weight: 780; margin-top: 0.12rem; }

/* Compact widgets */
div[data-baseweb="textarea"] textarea { border-radius: 14px !important; padding: 0.8rem 0.85rem !important; }
div[data-baseweb="input"] input { border-radius: 14px !important; }
div[data-baseweb="select"] > div { border-radius: 14px !important; }
button[kind="primary"]{ border-radius: 14px !important; }
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------- Helpers ----------------------
def safe_text(x: Any) -> str:
    return html.escape("" if x is None else str(x))

def pretty_json(obj: Any) -> str:
    try:
        return json.dumps(obj, indent=2, ensure_ascii=False)
    except Exception:
        return str(obj)

def call_api(payload: Dict[str, Any]) -> Dict[str, Any]:
    r = requests.post(API_URL, json=payload, timeout=60)
    r.raise_for_status()
    return r.json()

def health_ok() -> bool:
    # optional, non-blocking
    try:
        base = API_URL.replace("/api/ask", "/health")
        rr = requests.get(base, timeout=2)
        return rr.ok
    except Exception:
        return True

def fallback_state(data: Dict[str, Any]) -> bool:
    # Your backend returns fallback_used; also consider retrieved_count == 0
    if data.get("fallback_used") is True:
        return True
    if data.get("fallback") is True:
        return True
    if data.get("retrieved_count") == 0 and not (data.get("citations") or []):
        return True
    ans = data.get("answer", "")
    if isinstance(ans, str) and "FALLBACK" in ans.upper():
        return True
    return False

def chips(pairs: List[tuple]):
    items = []
    for k, v in pairs:
        if v is None or v == "":
            continue
        items.append(f"<span class='chip'><b>{safe_text(k)}:</b> {safe_text(v)}</span>")
    if not items:
        st.markdown("<span style='color:rgba(255,255,255,0.62)'>—</span>", unsafe_allow_html=True)
        return
    st.markdown("<div class='chips'>" + "".join(items) + "</div>", unsafe_allow_html=True)


def build_refined_question(base_question: str, answers: Dict[int, str]) -> str:
    refined = base_question.strip()
    # Append answers as extra context (simple + robust)
    for _, v in answers.items():
        v = (v or "").strip()
        if v:
            refined += f" | {v}"
    return refined


# ---------------------- Session state ----------------------
if "last_payload" not in st.session_state:
    st.session_state.last_payload = None
if "last_data" not in st.session_state:
    st.session_state.last_data = None
if "last_question" not in st.session_state:
    st.session_state.last_question = ""


# ---------------------- Header ----------------------
online = health_ok()
st.markdown(
    f"""
<div class="topbar">
  <div class="row">
    <div class="brand">
      <div class="logo">🩺</div>
      <div>
        <div class="h-title">MedGuide AI</div>
        <div class="h-sub">RAG-first medical assistant • answers from internal docs when available • clarifies when not</div>
      </div>
    </div>
    <div class="badges">
      <span class="badge">
        <span class="dot" style="background:{'rgba(34,197,94,0.95)' if online else 'rgba(239,68,68,0.95)'}"></span>
        {('Online' if online else 'Offline')}
      </span>
      <span class="badge">Endpoint: <code style="font-size:0.82rem;">{safe_text(API_URL)}</code></span>
    </div>
  </div>
</div>
""",
    unsafe_allow_html=True,
)


# ---------------------- Layout ----------------------
left, right = st.columns([0.64, 0.36], gap="large")


# ---------------------- Right: Controls ----------------------
with right:
    st.markdown("<div class='ctitle'>Controls</div>", unsafe_allow_html=True)
    st.markdown("<div class='csub'>Optional — router can infer, but these improve accuracy.</div>", unsafe_allow_html=True)

    medicine_name = st.text_input("Medicine (optional)", placeholder="Paracetamol")
    condition_name = st.text_input("Condition (optional)", placeholder="Fever and Mild Pain Episode")
    section = st.selectbox(
        "Section (optional)",
        options=[
            "", "indications", "warnings", "dosage", "side_effects", "storage", "disclaimer",
            "symptoms", "risk_factors", "urgent_help", "management"
        ],
        index=0,
    )

    cA, cB = st.columns(2)
    with cA:
        k = st.slider("Top-K", 1, 10, 5)
    with cB:
        enable_fallback_llm = st.toggle("Enable fallback", value=True)

    model = st.text_input("Ollama model", value="llama3.1")

    st.markdown("</div>", unsafe_allow_html=True)

    st.write("")

    st.markdown("<div class='card tight'>", unsafe_allow_html=True)
    st.markdown("<div class='ctitle'>How it behaves</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='csub' style='margin-bottom:0;'>"
        "• If docs are found → shows answer + sources<br/>"
        "• If docs are missing → asks follow-ups (fallback state)<br/>"
        "• Then retries with refined context automatically"
        "</div>",
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)


with left:
    st.markdown("<div class='ctitle'>Ask a medical question</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='csub'>Try: dosage, warnings, side effects, or condition management.</div>",
        unsafe_allow_html=True,
    )

    query = st.text_area(
        "Question",
        label_visibility="collapsed",
        value=st.session_state.last_question,
        placeholder="Example: What is the dosage of Paracetamol for adults? What are fever red flags?",
        height=120,
    )

    ask = st.button("Ask MedGuide", type="primary", use_container_width=True, disabled=not query.strip())
    st.markdown("</div>", unsafe_allow_html=True)

    if ask:
        payload = {
            "question": query.strip(),
            "medicine_name": (medicine_name.strip() or None),
            "condition_name": (condition_name.strip() or None),
            "section": (section.strip() or None),
            "k": int(k),
            "model": (model.strip() or None),
            "enable_fallback_llm": bool(enable_fallback_llm),
        }

        with st.spinner("Thinking..."):
            try:
                data = call_api(payload)
            except Exception as e:
                st.error(f"API call failed: {e}")
                st.stop()

        st.session_state.last_payload = payload
        st.session_state.last_data = data
        st.session_state.last_question = query.strip()

    data: Optional[Dict[str, Any]] = st.session_state.last_data
    payload: Optional[Dict[str, Any]] = st.session_state.last_payload

    if data:
        st.write("")

        # Meta chips
        st.markdown("<div class='card tight'>", unsafe_allow_html=True)
        st.markdown("<div class='ctitle'>Session</div>", unsafe_allow_html=True)

        chips([
            ("intent", data.get("intent")),
            ("confidence", data.get("intent_confidence")),
            ("retrieved", data.get("retrieved_count")),
            ("specialist", data.get("specialist")),
        ])

        st.markdown("</div>", unsafe_allow_html=True)

        st.write("")

        # Tabs: Answer / Follow-ups / Sources / Raw
        tab1, tab2, tab3, tab4 = st.tabs(["Answer", "Fallback Follow-ups", "Sources", "Raw"])

        # ---------------- Answer ----------------
        with tab1:
            st.markdown("<div class='card'>", unsafe_allow_html=True)
            st.markdown("<div class='ctitle'>Answer</div>", unsafe_allow_html=True)

            ans = data.get("answer", "")
            if isinstance(ans, dict):
                st.markdown("<div class='csub'>Structured response</div>", unsafe_allow_html=True)
                st.write(ans)
            else:
                st.write(ans)

            # Prefer safety_note; if fallback_safety_note exists, show it too
            safety = data.get("safety_note") or ""
            fallback_safety = data.get("fallback_safety_note") or ""
            if safety:
                st.info(safety)
            if fallback_state(data) and fallback_safety and fallback_safety != safety:
                st.info(fallback_safety)

            st.markdown("</div>", unsafe_allow_html=True)

        # ---------------- Fallback Follow-ups ----------------
        with tab2:
            is_fb = fallback_state(data)
            followups = data.get("followup_questions") or []

            st.markdown("<div class='ctitle'>Clarification required</div>", unsafe_allow_html=True)

            if not is_fb:
                st.markdown(
                    "<div class='csub'>Not in fallback state. You already have a document-grounded response.</div>",
                    unsafe_allow_html=True,
                )
                st.markdown("</div>", unsafe_allow_html=True)
            else:
                st.markdown(
                    "<div class='csub'>No relevant internal documents were found (or the query is ambiguous). "
                    "Answer these questions and I’ll retry with improved context.</div>",
                    unsafe_allow_html=True,
                )

                if not followups:
                    st.warning("Fallback detected, but no follow-up questions were provided by backend.")
                else:
                    st.warning("Please fill these follow-ups, then click Continue to re-run the query.")

                    followup_answers: Dict[int, str] = {}
                    for i, q in enumerate(followups):
                        followup_answers[i] = st.text_input(
                            q,
                            key=f"followup_{i}",
                            placeholder="Type here…",
                        )

                    c1, c2 = st.columns([0.64, 0.36])
                    with c1:
                        cont = st.button("Continue (retry with context)", type="primary", use_container_width=True)
                    with c2:
                        clear = st.button("Clear", use_container_width=True)

                    if clear:
                        for i in range(len(followups)):
                            st.session_state.pop(f"followup_{i}", None)
                        st.rerun()

                    if cont:
                        if not payload:
                            st.error("Missing previous payload. Ask once, then retry from follow-ups.")
                            st.stop()

                        refined_q = build_refined_question(payload["question"], followup_answers)
                        new_payload = dict(payload)
                        new_payload["question"] = refined_q

                        with st.spinner("Retrying with refined context..."):
                            try:
                                new_data = call_api(new_payload)
                            except Exception as e:
                                st.error(f"API call failed: {e}")
                                st.stop()

                        st.session_state.last_payload = new_payload
                        st.session_state.last_data = new_data

                        # Optional: keep the followup fields (or clear them)
                        for i in range(len(followups)):
                            st.session_state.pop(f"followup_{i}", None)

                        st.rerun()

                st.markdown("</div>", unsafe_allow_html=True)

        # ---------------- Sources ----------------
        with tab3:
            st.markdown("<div class='card'>", unsafe_allow_html=True)
            st.markdown("<div class='ctitle'>Sources</div>", unsafe_allow_html=True)

            citations = data.get("citations") or []
            used = data.get("citations_used") or []

            if not citations:
                st.markdown("<div class='csub'>—</div>", unsafe_allow_html=True)
                if fallback_state(data):
                    st.caption("No internal sources were retrieved (fallback state).")
            else:
                st.markdown(
                    f"<div class='csub'>Retrieved: <b>{data.get('retrieved_count', len(citations))}</b> "
                    f"| Used: <b>{safe_text(used)}</b></div>",
                    unsafe_allow_html=True,
                )
                with st.expander("View citations JSON"):
                    st.code(pretty_json(citations), language="json")

            st.markdown("</div>", unsafe_allow_html=True)

        # ---------------- Raw ----------------
        with tab4:
            st.markdown("<div class='card'>", unsafe_allow_html=True)
            st.markdown("<div class='ctitle'>Raw JSON</div>", unsafe_allow_html=True)
            st.code(pretty_json(data), language="json")
            st.markdown("</div>", unsafe_allow_html=True)

        # ---------------- Right-side Debug (optional) ----------------
        with right:
            st.write("")
            st.markdown("<div class='card tight'>", unsafe_allow_html=True)
            st.markdown("<div class='ctitle'>Signals</div>", unsafe_allow_html=True)

            is_fb = fallback_state(data)
            st.markdown("<div class='kvgrid'>", unsafe_allow_html=True)

            signals = [
                ("fallback_used", data.get("fallback_used")),
                ("retrieved_count", data.get("retrieved_count")),
                ("intent", data.get("intent")),
                ("intent_conf", data.get("intent_confidence")),
            ]
            for kname, vval in signals:
                st.markdown(
                    f"<div class='kv'><div class='k'>{safe_text(kname)}</div><div class='v'>{safe_text(vval)}</div></div>",
                    unsafe_allow_html=True,
                )

            st.markdown("</div>", unsafe_allow_html=True)

            if is_fb:
                st.markdown("<hr/>", unsafe_allow_html=True)
                st.markdown("<div class='ctitle'>Fallback reason</div>", unsafe_allow_html=True)
                st.caption("Docs missing / intent unclear → asking follow-ups, then retrying.")

            st.markdown("</div>", unsafe_allow_html=True)
