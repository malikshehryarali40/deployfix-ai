# DeployFix AI — Application Troubleshooting Agent
**Author:** Shehryar Ali | AI Engineering assignment

A single, model-driven Gemini agent investigates deployment incidents; it selects relevant tools, collects evidence, proposes a safe missing-file repair when warranted, and generates a report. Streamlit displays the actual calls and downloadable results. No GitHub write access or command execution.

## Start on Streamlit
1. Upload **app.py**, **agent.py**, **requirements.txt**, **README.md**, and **.streamlit/config.toml** (preserve the hidden directory) to the root of a GitHub repo, e.g. `deployfix-ai`.
2. In Streamlit Community Cloud choose your repo, main branch, `app.py` and Python 3.12. No server Secrets are required; the UI accepts your Gemini API key via a password field.
3. Use **Offline demo (no key)** first: select an example and Run diagnosis. This is explicitly deterministic and not an LLM demonstration.
4. Select **Gemini agent (real tool selection)** and enter your own Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey). The model defaults to `gemini-3.5-flash-lite`; choose another Gemini model with function calling if your account does not support it. Confirm permission, select an example, and run. Download the report, trace, and any generated file.
5. For a real incident, select **Your public project**, give a public GitHub repository, sanitized log, and optional supported health URL. The app reads only; nothing is pushed.

## Local
Python 3.12 recommended.
```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
python -m unittest -v test_agent.py  # if using assignment bundle
```

## Tools
- `read_error_log`: sanitizes common secrets and extracts error evidence.
- `inspect_repository`: reads a public GitHub file tree and selected text files.
- `check_configuration`: detects divergent exact dependency pins, known missing dependencies, and environment-key references.
- `check_api_health`: one pinned-public-IP TLS GET of a user-supplied supported hosting health URL, no redirects or body.
- `propose_missing_file`: generates a review-only text-file download if the tree confirms the path is absent; never auto-edits files.
- `write_diagnostic_report`: saves the diagnosis, severity, evidence, and next steps.

The Gemini REST API is called using the standard library. The complete model response parts (including thought signatures) are preserved; the model returns function calls and the local dispatcher executes them, then returns structured tool results. There is no fixed tool workflow in Gemini mode; the fixture-only offline mode has a fixed workflow for preview/testing. See [Gemini function calling documentation](https://ai.google.dev/gemini-api/docs/function-calling).

## Assignment test cases
| Incident | Expected evidence |
|---|---|
| Missing stylesheet | Log and repository tree confirm missing asset; generated CSS download |
| Missing API configuration | KeyError and environment reference; no real secret created |
| Conflicting dependencies | Two exact Streamlit pins; recommendation to retain one compatible version |
| API service unavailable | 503 fixture status and health route; reason behind outage remains unknown |

## Privacy and limitations
Only public repos, sanitized logs and supported public HTTPS health URLs. Best-effort redaction is not a guarantee; remove secrets/member/customer data before uploading. If using Gemini, relevant evidence goes to Google. Repository reads are size-limited, incomplete trees cannot establish absence, no redirects, no arbitrary shell, no credential files, no generated code execution, no repository edits. File proposals are illustrative and need review. History is session-only. The health tool accepts standard health/status routes on Streamlit, Render, Vercel, Railway and GitHub Pages, plus example.com/httpbin.org; no custom domains in this coursework build. GitHub/API rate limits and model limits can affect live runs. The config checker is deliberately narrow, not a full dependency solver. If Gemini reports quota or access issues, check the key/model and retry when allowed.

## Submission
The separate assignment notebook contains all agent source, four offline test outputs, four live Gemini cells and a results ZIP exporter. Open in Colab; store your key in Colab Secrets as `GEMINI_API_KEY` with notebook access or `GOOGLE_API_KEY`, run the setup cell, then run the four live tests individually. Save the outputs and take screenshots of live results (hide the key). Offline screenshots and test traces are labelled as offline; they do not satisfy the live agent execution evidence on their own.

**Verified locally:** four deterministic incident scenarios, 10 unittest checks (including scripted-provider tool loop and safety), and Streamlit end-to-end component tests. Live Gemini requires the user's key; live endpoint probing could not be verified from the development network.
