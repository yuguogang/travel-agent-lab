# travel-agent-lab

A minimal travel planning agent built on the OpenAI-compatible chat API
(DeepSeek by default), with tool calling, a CLI, a notebook and smoke tests.

## Structure

```text
travel-agent-lab/
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
├── config.py               # env-driven settings
├── app/
│   ├── __init__.py
│   ├── llm.py              # DeepSeek/OpenAI client wrapper
│   ├── tools.py            # tools + registry
│   ├── agent.py            # single/multi-turn agent loop
│   └── schemas.py          # message / tool / result dataclasses
├── scripts/
│   └── chat.py             # CLI entry
├── notebooks/
│   └── 01-prototype.ipynb  # prototyping playground
└── tests/
    └── test_smoke.py
```

## Quick start

```bash
cd travel-agent-lab
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then set DEEPSEEK_API_KEY
python scripts/chat.py
```

## Tests

```bash
pytest -q
```

## Configuration

| Variable | Description | Default |
| --- | --- | --- |
| `DEEPSEEK_API_KEY` / `OPENAI_API_KEY` | API key | – |
| `LLM_BASE_URL` | API endpoint | `https://api.deepseek.com` |
| `LLM_MODEL` | Model name | `deepseek-chat` |
| `LLM_TEMPERATURE` | Sampling temperature | `0.3` |
| `LLM_MAX_TOKENS` | Max response tokens | `2048` |
| `AGENT_MAX_TURNS` | Max tool-loop turns | `6` |
