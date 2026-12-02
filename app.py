"""Streamlit demo:  streamlit run app.py"""
import streamlit as st

from engine import llm
from engine.data import load_jobs, load_learners, load_taxonomy
from engine.evidence import build_evidence
from engine.interview import generate_questions, record_answer
from engine.matcher import rank_jobs
from engine.resume import generate_bullets
from engine.scoring import estimate_proficiency, summarize

st.set_page_config(page_title="Cynbit Evidence Engine (PoC)", layout="wide")
TAX = load_taxonomy()

st.title("Evidence-grounded Career Prep engine")
st.caption("Proof of concept for Cynbit Studio / BitElevate. All learners, PRs and jobs are synthetic.")

learners = {f"{l['name']} - {l['lab']}": l for l in load_learners()}
choice = st.sidebar.selectbox("Learner", list(learners))
use_llm = st.sidebar.toggle("Use LLM (needs ANTHROPIC_API_KEY)", value=False, disabled=not llm.available())
st.sidebar.write("LLM available" if llm.available() else "Offline mode: deterministic templates")

ev = build_evidence(learners[choice], TAX)
key = f"state-{ev['id']}"
if key not in st.session_state:
    st.session_state[key] = estimate_proficiency(ev, TAX)
state = st.session_state[key]
summary = summarize(state)

radar, interview, resume, jobs, evid = st.tabs(["Skill Radar", "Mock Interview", "Resume", "Job Match", "Evidence"])

with radar:
    st.subheader("Skill Radar")
    st.bar_chart({TAX[s]["name"]: v["mean"] for s, v in summary.items()}, horizontal=True)
    st.dataframe([{"Skill": TAX[s]["name"], "Mean": v["mean"], "Uncertainty (std)": v["std"],
                   "Evidence": ", ".join(v["evidence_ids"]), "Recovered after feedback": v["growth"]}
                  for s, v in sorted(summary.items(), key=lambda kv: -kv[1]["mean"])], width="stretch")

with interview:
    st.subheader("Questions about your own pull requests")
    qkey = f"q-{ev['id']}-{use_llm}"
    if qkey not in st.session_state:
        st.session_state[qkey] = generate_questions(ev, summary, TAX, n=4, use_llm=use_llm)
    for i, q in enumerate(st.session_state[qkey]):
        st.markdown(f"**Q{i+1}** ({q['tier']}, cites `{q['evidence_id']}`, {q['source']}): {q['question']}")
        ans = st.text_area("Your answer", key=f"a-{ev['id']}-{i}", height=90)
        if st.button("Score answer", key=f"b-{ev['id']}-{i}") and ans.strip():
            r = record_answer(state, q, ans, TAX)
            st.success(f"Score {r['score']}: {r['feedback']} (Skill Radar updated)")

with resume:
    st.subheader("Resume bullets (each claim cites a PR)")
    for b in generate_bullets(ev, TAX, top_n=5, use_llm=use_llm):
        st.markdown(f"{'✅' if b['valid'] else '❌'} {b['text']}")
    st.caption("Validator rejects bullets that cite unknown PRs, or use numbers/technologies absent from the evidence.")
    st.text_input("Try a fabricated bullet", key="fake", placeholder="Scaled Redis cache to 10M users. [PR-14]")
    if st.session_state.get("fake"):
        from engine.resume import validate_bullet
        ok, why = validate_bullet(st.session_state["fake"], ev, TAX)
        (st.success if ok else st.error)(why)

with jobs:
    st.subheader("Matches by demonstrated skill")
    for m in rank_jobs(load_jobs(), summary, TAX):
        with st.expander(f"{m['score']:.2f}  {m['title']}  ({m['company']})"):
            st.write(m["explanation"])
            for s, c in m["covered"].items():
                st.write(f"- {TAX[s]['name']}: {c['mean']:.2f} (evidence {', '.join(c['evidence_ids'])})")
            for g in m["gaps"]:
                st.write(f"- Gap: **{g['name']}** -> learn in {g['learn_in']}")

with evid:
    st.subheader("Structured evidence record")
    st.json(ev["prs"])
