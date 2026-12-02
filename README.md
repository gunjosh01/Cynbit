# Cynbit Evidence Engine (AI/ML PoC)

A proof of concept for **evidence-grounded Career Prep** at Cynbit (Studio + BitElevate): turn verified pull-request history into a skill profile, then use that profile to run a mock interview on the learner's *own* work, write résumé bullets that cannot claim anything unproven, and match jobs with an explained gap plan.

> All learners, PRs and jobs in `data/` are **synthetic**. No Cynbit internal data was used.

## Deliverables

| Required | Where |
|---|---|
| AI Opportunity Report | [`docs/ai_opportunity_report.md`](docs/ai_opportunity_report.md) |
| AI/ML Proof of Concept | this repo: `engine/`, `app.py` (Streamlit), `engine/cli.py` |
| Technical Approach Report | [`docs/technical_approach.md`](docs/technical_approach.md) |

## Quick start

```bash
pip install -r requirements.txt
python -m engine.cli demo --learner L001     # full pipeline in the terminal (L001, L002, L003)
streamlit run app.py                         # interactive demo
python -m pytest -q                          # 24 tests
python -m eval.run_eval                      # guardrail evaluation -> eval/results.md
```

Works fully offline. Optionally set `ANTHROPIC_API_KEY` (and `CYNBIT_LLM_MODEL`) and pass `--llm` / use the sidebar toggle to have an LLM write questions and résumé bullets. LLM output goes through the same validators and falls back to templates on failure.

## How it works

1. `evidence.py` tags each PR with skills touched and skills a reviewer flagged.
2. `scoring.py` keeps a Beta posterior per skill (mean and uncertainty), updated by PR outcomes and interview answers.
3. `interview.py` picks weak/uncertain/"recovered after feedback" skills and asks about the learner's own PRs; answers are scored against a rubric and feed back into the profile.
4. `resume.py` writes bullets and **rejects** any that cite unknown PRs or use numbers/technologies absent from the cited evidence.
5. `matcher.py` ranks jobs on demonstrated skill and points each gap to the BitElevate phase that teaches it.

## Honest limitations

Keyword tagger and concept-coverage scorer are offline stand-ins for LLM components; weights are hand-set; evaluation is on synthetic data and shows the guardrails work, not real-world accuracy. The LLM path was not executed here (no API key). Details in `docs/technical_approach.md` §6.

## Layout

```
engine/   data, evidence, scoring, interview, resume, matcher, llm, cli
data/     taxonomy.json, learners.json (synthetic), jobs.json (synthetic)
tests/    24 unit tests      eval/   guardrail evaluation harness
docs/     opportunity report, technical approach report
app.py    Streamlit demo
```
