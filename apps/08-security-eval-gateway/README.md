# Project 8: Capstone — AI Security, Eval & Red-Team Gateway

FastAPI security proxy + automated adversarial red-team runner gating deployments on prompt-injection bypass rate (`<= 2%`) and PII leakage (`0%`).

```powershell
uv pip install -e "apps/08-security-eval-gateway[dev]"
uv run pytest apps/08-security-eval-gateway/tests
uv run streamlit run apps/08-security-eval-gateway/app.py
```
