# Company Policy Q&A Assistant

A web service, built with FastAPI, that answers employee questions about company policy.

It reads 10 policy documents. Each answer names the document and section it came from. If the documents do not cover a question, the service refuses to answer.

All policy documents are fictional. They were written for a recruitment assessment. Kestrel Nova Ltd is not a real company.

## What the service does

- `POST /ask` takes a question and returns either an answer with citations, or a refusal.
- `GET /health` checks that the service is running.
- Answers come only from the policy text. The model is told not to use outside knowledge.
- Every quote in an answer is checked against the policy text before the answer is sent.

## Models and services used

| Part            | What we used                                  | Where it runs                                                  |
| --------------- | --------------------------------------------- | -------------------------------------------------------------- |
| Answer model    | `llama3.2:3b`, through Ollama                 | On your computer. In our tests it ran on the CPU.              |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2`      | On your computer. It downloads on the first run (about 90 MB). |
| Vector store    | Qdrant Cloud, cluster in the eu-west-2 region | In the cloud. Needs a URL and an API key.                      |

API keys are never written in the code. They are read from a file called `.env`. Git ignores that file, so it is never uploaded.

## Changes after the graded run

The graded results in `eval/results.csv` were produced before the final cleanup.

After that run, we:

- Removed the unused `GeminiClient` class and the Google imports from `app/llm_client.py`. The file now only parses and validates the model's JSON reply.
- Corrected old comments that still said Gemini. The service uses Ollama.
- Removed the unused `google-genai`, `openai` and `ollama` Python packages. The service calls Ollama over HTTP with `httpx`.
- Removed the unused root `main.py` file created by `uv init`.
- Kept the server address as `0.0.0.0:8000`.
- Deleted the backup copies of the graded run. `eval/results.csv` and `eval/raw_responses.json` are kept as the graded run's output.

These changes did not change the search, prompt, Ollama request, citation check, `TOP_K`, or similarity threshold.

## Requirements

- Windows. The commands below use Git Bash. Windows PowerShell notes are marked.
- Python 3.14 or newer.
- uv, the Python package manager.
- Ollama, the program that runs the answer model.
- A Qdrant Cloud cluster, with its URL and API key.
- Internet access on the first run, to download the embedding model and to reach Qdrant.

## Project files

Run from the `backend` folder. Each file has one main job.

| File or folder            | Job                                                                                              |
| ------------------------- | ------------------------------------------------------------------------------------------------ |
| `policies/`               | The 10 policy files (`.md`). The file name, without `.md`, is the document ID.                   |
| `app/main.py`             | Creates the web service, sets the error formats, and starts the server.                          |
| `app/config.py`           | Reads settings from `.env`.                                                                      |
| `app/startup.py`          | Builds the parts the service needs and updates the index when it starts.                         |
| `app/loader.py`           | Loads the policy files from the `policies/` folder.                                              |
| `app/hashing.py`          | Makes a fingerprint (SHA-256) of each policy file, so changes can be detected.                   |
| `app/chunker.py`          | Splits each policy file into sections (chunks).                                                  |
| `app/embedder.py`         | Turns text into vectors (lists of numbers that describe meaning).                                |
| `app/vector_store.py`     | Every Qdrant operation: store, search, and delete.                                               |
| `app/indexer.py`          | Re-indexes only the files that changed.                                                          |
| `app/pipeline.py`         | Runs one question through the steps: search, threshold, Ollama call, citation check, retry.      |
| `app/prompts.py`          | The instructions sent to the Ollama model, and the message that holds the sources.               |
| `app/ollama_client.py`    | Sends the question and sources to Ollama and reads the reply.                                    |
| `app/llm_client.py`       | Parses and validates the model's JSON reply. It does not call a model.                           |
| `app/citation_check.py`   | Checks that each citation points to a real section and that each quote is in it.                 |
| `app/schemas.py`          | The shape of requests and responses.                                                             |
| `app/errors.py`           | The error types and their messages.                                                              |
| `app/routes/ask.py`       | Handles `POST /ask`.                                                                             |
| `app/routes/health.py`    | Handles `GET /health`.                                                                           |
| `scripts/build_index.py`  | Updates the index from the command line.                                                         |
| `scripts/test_ollama.py`  | Sends one short message to Ollama, to check that it works and how long it takes.                 |
| `eval/test_questions.csv` | The 15 test questions.                                                                           |
| `eval/run_eval.py`        | Sends the 15 questions to the service and writes `results.csv`. Also counts the graded outcomes. |
| `eval/results.csv`        | The answers from the service, with the outcome and notes we graded by hand.                      |
| `eval/raw_responses.json` | The exact replies from the service for each question, from the graded run.                       |
| `tests/`                  | Automatic tests for the chunker, citation check, and fingerprints.                               |
| `.env.example`            | A list of the settings, with placeholder values only. Safe to share.                             |
| `.env`                    | Your real settings and keys. Not in Git. You create it yourself.                                 |
| `.gitignore`              | Keeps `.env`, caches, and local files out of Git.                                                |
| `pyproject.toml`          | The project name, the Python version, and the packages it needs.                                 |
| `uv.lock`                 | The exact package versions, so everyone installs the same ones.                                  |

## Setup

Do these steps in order.

**Step 1. Get the code.**

```bash
git clone https://github.com/Ibeotah/company-policy-backend.git
cd company-policy-backend
```

Make sure you are in the folder that contains `pyproject.toml`.

**Step 2. Install the Python packages.**

```bash
uv sync
```

This reads `pyproject.toml` and installs every package into a `.venv` folder.

**Step 3. Create your `.env` file.**

Git Bash:

```bash
cp .env.example .env
```

PowerShell:

```powershell
copy .env.example .env
```

Open `.env` in a text editor. Replace these placeholder values with your own:

- `QDRANT_URL`: your Qdrant cluster URL, including port `:6333`.
- `QDRANT_API_KEY`: your Qdrant API key.

Set `OLLAMA_MODEL=llama3.2:3b`. Leave the other values as they are, unless you have a reason to change them.

**Step 4. Install Ollama and download the model.**

1. Download Ollama from https://ollama.com and install it.
2. Open Ollama. If it asks you to sign in, you can skip this and use Ollama locally.
3. Check the install. Open a new Git Bash window and run:

```bash
ollama --version
```

It should print a version number.

4. Download the answer model:

```bash
ollama pull llama3.2:3b
```

5. Check that the model is there:

```bash
ollama list
```

`llama3.2:3b` should appear in the list.

**Step 5. Run the tests (optional, to check the code).**

```bash
uv run python -m pytest
```

The result should end with `9 passed`.

**Step 6. Build the index (optional).**

```bash
uv run python -m scripts.build_index
```

The service also builds the index when it starts, because `AUTO_INDEX_ON_STARTUP=true`. This command is useful when you want to see the result before you start the service.

**Step 7. Start the service.**

Keep Ollama running. Then run:

```bash
uv run python -m app.main
```

Wait until the terminal shows `Service ready` and `Uvicorn running on http://0.0.0.0:8000`. Keep this terminal open. The service stops when you close it.

`0.0.0.0` means the server listens on every network connection. It is not a page address. Open `http://localhost:8000` in your browser.

## Test the service

Open a second terminal.

**Check the health endpoint:**

```bash
curl.exe http://localhost:8000/health
```

Expected reply:

```json
{ "status": "ok" }
```

**Ask a question that the documents answer.** Create a file called `body.json` in the `backend` folder with this text:

```json
{
  "question": "How many days of annual leave do I get after my probation ends?"
}
```

Then send it:

```bash
curl.exe -X POST http://localhost:8000/ask -H "Content-Type: application/json" --data-binary "@body.json"
```

The reply has `"answered": true`, an answer, and at least one citation, for example `{"doc_id": "01_annual_leave_policy", "section": "3", "quote": "..."}`.

**Ask a question that the documents do not answer.** Change `body.json` to:

```json
{ "question": "Can I bring my dog to the office?" }
```

The reply is a refusal:

```json
{
  "question": "Can I bring my dog to the office?",
  "answered": false,
  "answer": "The policy documents do not contain information about this.",
  "citations": []
}
```

**Send an empty question.** A question with only spaces returns HTTP 422 with an `error` message.

On macOS or Linux, use `curl` instead of `curl.exe`.

## Run the evaluation

The evaluation sends the 15 questions in `eval/test_questions.csv` to the service. The service must be running first.

**Warning:** `--force` replaces `eval/results.csv` and `eval/raw_responses.json`. Do not run it on the submitted graded file unless you intend to replace it.

**Step 1. Collect the answers.** In a second terminal:

```bash
uv run python -m eval.run_eval --force
```

This writes `eval/results.csv` and `eval/raw_responses.json`. The submitted `eval/results.csv` is already graded. `raw_responses.json` is generated output and is not required for grading.

**Step 2. Grade each row by hand.** Open `eval/results.csv` and fill in two columns:

- `outcome`: one of `correct`, `partially_correct`, `incorrect`, `correct_refusal`, `wrong_refusal`, `missed_refusal`.
- `notes`: for any outcome other than `correct` or `correct_refusal`, say what went wrong.

For each answered row, check that the answer is right, that the cited section is right, and that the quote is in that section.

**Step 3. Count the outcomes.**

```bash
uv run python -m eval.run_eval --summarize
```

## Design choices and reasons

**1. How documents are split.** Each numbered section (for example `## 3. Medical certificate`) is one chunk. The section number and title stay with the text. A section longer than 800 characters is split between lines, never inside a line. Each piece keeps the same section number.

- Reason: citations name a section, so one section should be one unit of search.
- Reason: pieces of at most 800 characters keep the text sent to the model short. This matters because the model runs on the CPU.
- The first index run produced 48 chunks from the 10 files. The 800-character limit was chosen by us and was not tuned on results.

**2. The embedding model.** `sentence-transformers/all-MiniLM-L6-v2`.

- Reason: it is small (about 90 MB), free, and runs on your computer, so no key is needed.
- Each chunk is embedded with its document title and section title added. This helps the search understand the topic.
- Vectors are compared with cosine distance, which measures how similar their directions are.

**3. How many chunks are retrieved.** `TOP_K=5`. The search returns the 5 closest chunks, and only from the current version of each file.

- Reason: some questions need two sections. For example, question 11 needs the hotel limit (section 4) and the approval rule (section 1).
- In our tests, `TOP_K=3` gave more HTTP 500 errors (10 of 15) than `TOP_K=5`. Other things also changed between those runs, so this is a test result, not a proof.

**4. How refusal works.** There are two checks.

- **Similarity check.** If the best chunk scores below `SIMILARITY_THRESHOLD` (0.35), the service refuses at once. The model is not called. Reason: if no policy text is close to the question, the model has nothing to base an answer on.
- **Model check.** The model replies with `"answerable": false` when the sources do not answer the question. The service then refuses.

A refusal returns HTTP 200, `"answered": false`, the fixed refusal text, and an empty `citations` list.

Why 0.35: it is a starting value from a few exploratory runs, not a tuned value. Earlier runs gave low scores for unsupported questions (for example 0.3118 and 0.3083) and a high score for an answered question (0.8382). Those scores are not from the final graded run. The threshold can refuse a valid question if its score is low, or send an unsupported question to the model if its score is high.

**5. How citations are checked.** After the model answers, the service checks each citation:

1. The `doc_id` and `section` must match a chunk the search returned.
2. The quote must appear word for word in that chunk.

Before comparing, the check removes `**`, `*`, `#`, and `-`, and it collapses extra spaces. It removes these from both the quote and the policy text.

Quotes keep any `**` marks that appear in the policy files. The check ignores these marks, so they do not affect the result.

If the check fails, the model is asked once more, and the problems are listed in the message. If the second reply also fails, the service returns HTTP 500 with the message `could not produce a verifiable answer`.

Reason: the contract requires every quote to be real. Limitation: the check is strict. A correct answer can be rejected if the quote differs in wording or punctuation.

**6. How the index stays up to date.** At startup, the service compares each file's fingerprint with the fingerprint stored in Qdrant.

- Changed files are embedded again. Their old chunks are deleted only after the new chunks are uploaded and counted.
- Unchanged files are skipped.
- Chunks of files that were removed from `policies/` are deleted.

Reason: the whole index is not rebuilt on every start, and a failed upload never leaves a file without chunks.

**7. The time limit.** The contract says each request must finish within 60 seconds.

- Each model call has a limit of `LLM_TIMEOUT_SECONDS` (25 seconds). If a call times out, the service returns HTTP 500 at once.
- At most two model calls are made per question: the first answer, and one retry after a failed citation check.
- The worst case is about 50 seconds plus search time.

We did not measure every request in the graded run.

**8. Error responses.** Bad input returns HTTP 422. An internal failure returns HTTP 500. Both return `{"error": "..."}`. A failure is never reported as a refusal.

## Known limitations

- **Speed.** The answer model runs on the CPU. In the graded run, 5 of the 15 questions returned HTTP 500, because the service did not get a usable reply from the model in time.
- **Strict citation check.** Some correct answers may be rejected because of small differences in the quote.
- **Short answers.** Some correct answers give only the main fact. For example, question 4 gives Tuesday and Thursday but not the 2-days-per-week minimum.
- **Partial answers.** Some answers leave out part of a question. For example, question 11 did not name the approver.
- **Few examples.** The 0.35 threshold and the 800-character limit were set from very few runs.
- **Hardware.** Speed and results depend on your computer and on Ollama being running with `llama3.2:3b` downloaded.
- **Manual grading.** One person graded the 15 results by hand.
- **Brief mismatch.** The brief expected question 13 to be answerable, but the policy files contain no pension, retirement, superannuation, equity or grant text. The service correctly refused it.

## Results on the 15 test questions

Graded run: `TOP_K=5`, model `llama3.2:3b`. The service returned HTTP 200 for 10 questions and HTTP 500 for 5.

| id  | Outcome         | Notes                                                                                                                                                                                                |
| --- | --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | incorrect       | HTTP 500: model provider is unavailable. The answer is in section 3 of the annual leave policy.                                                                                                      |
| 2   | incorrect       | HTTP 500: model provider is unavailable. The answer is in section 5 of the annual leave policy.                                                                                                      |
| 3   | correct         |                                                                                                                                                                                                      |
| 4   | correct         | Gives the anchor days only. It does not mention the 2-days-per-week minimum.                                                                                                                         |
| 5   | correct         |                                                                                                                                                                                                      |
| 6   | correct         |                                                                                                                                                                                                      |
| 7   | incorrect       | HTTP 500: model provider is unavailable. The answer is in section 2 of the IT equipment policy.                                                                                                      |
| 8   | correct         |                                                                                                                                                                                                      |
| 9   | correct         |                                                                                                                                                                                                      |
| 10  | incorrect       | HTTP 500: model provider is unavailable. The answer is in section 2 of the code of conduct policy.                                                                                                   |
| 11  | incorrect       | Wrong conclusion. NGN 70,000 is below the NGN 80,000 limit, but the answer said it was above. The answer does not name the approver (section 1 says line manager approval is needed before booking). |
| 12  | incorrect       | HTTP 500: model provider is unavailable. The answer is in section 4 of the learning and development policy.                                                                                          |
| 13  | correct_refusal | The brief expected this to be answerable, but the policy files contain no pension text. The refusal is correct for these documents.                                                                  |
| 14  | correct_refusal | No pet text in the policies.                                                                                                                                                                         |
| 15  | correct_refusal | No stock option text in the policies.                                                                                                                                                                |

## Summary counts

These counts come from the graded run described above (`TOP_K=5`, the code version without the 55-second time budget). They are copied from the output of `eval.run_eval --summarize`.

```text
Questions: 15
Not yet reviewed: 0
Correct answers: 6
Correct refusals: 3
Failures: 6
  incorrect 6
  missed_refusal 0
  partially_correct 0
  wrong_refusal 0
```

The 6 failures are:

- 5 HTTP 500 errors (questions 1, 2, 7, 10, 12). The service did not get a usable reply from the model.
- 1 wrong answer (question 11).
