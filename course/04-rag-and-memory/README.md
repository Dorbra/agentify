# 04 — RAG and memory

**Time:** 3 to 4 hours.
**You finish with:** capstone milestone M3. Local runbooks, chunked, indexed in Chroma, exposed as `search_runbooks`, with sources in the tool result.

## Why this matters

You do not SSH to a host and read every log on the box to answer one question. You query the index that already exists. A model has the same constraint, and a tighter one: the context window. "Put the wiki in the prompt" fails the moment the wiki is larger than the window, and it fails sooner because the model gets worse as the window fills with irrelevant text.

RAG is the index. Memory is the session. They solve different problems. Retrieval is "what does our runbook say about CrashLoopBackOff?" A checkpoint thread is "what did this user already ask in this conversation?" Mixing them up is how agents either forget the runbook or paste the entire chat into every call.

The current LangChain retrieval guide lives at [RAG with Deep Agents](https://docs.langchain.com/oss/python/deepagents/rag). The older `/oss/python/langchain/rag` URL redirects there. That guide is a larger pattern: skills, subagents, offloading chunks to a filesystem. This module teaches the smaller pattern you want first, the same one you would ship behind a search box: chunk, embed, retrieve top-k, cite the source. The Deep Agents guide is the further reading once this feels small.

## What you'll learn

- Chunking on markdown headings, then on size.
- What an embedding is, including the lexical one this lab uses by default.
- Chroma as an in-process vector store, and `nomic-embed-text` when you want meaning rather than token overlap.
- RAG as a tool the model may call, rather than a step that always runs.
- Short-term memory (the thread) versus a document index.

## Prerequisites

- [Module 03](../03-langgraph/README.md).
- The fictional runbooks in `ops-agent/runbooks/`. Do not replace them with company documents in a public repo.

## The idea

```mermaid
flowchart LR
  md[Markdown runbooks] --> chunk[Chunk on headings]
  chunk --> embed[Embed each chunk]
  embed --> chroma[Chroma]
  question[User question] --> tool[search_runbooks]
  tool --> chroma
  chroma --> wrap[Wrap as untrusted text]
  wrap --> model[Model]
```

A DevOps analogy: chunks are log lines you indexed, not the whole journal. Top-k is a query limit. The source filename is the link you put in the incident channel so a human can open the page. Distance is a rank, not a truth value. A hit can be wrong. The model still has to read it, and module 05's rule applies: the text is data.

### Two embedders

`OPS_AGENT_EMBEDDINGS=hash` (the default) fits a vocabulary on the runbooks and stores a normalized bag-of-tokens in Chroma. "CrashLoopBackOff" matches the runbook that contains that token. "The pod keeps restarting" does not, because those words are not that token. This is good for tests and for the first afternoon, and it is a bad production embedder.

`OPS_AGENT_EMBEDDINGS=ollama` uses `OllamaEmbeddings(model="nomic-embed-text")`. Pull the model first (`ollama pull nomic-embed-text`, 274MB). Then a paraphrase can match. The index is rebuilt in memory when the process starts. There is no separate Chroma server to operate. That is the right call on a laptop. Bedrock Knowledge Bases is the managed version of this box, which module 09 names and does not create.

### RAG as a tool

`search_runbooks` is a tool, so the model calls it when the question is about a runbook and skips it for "what is a Deployment?" in the scripted router. A fixed retrieve-then-answer edge is better when every question must be grounded. A tool is better when many questions are not about the corpus. The capstone uses the tool. If you later see the model skipping retrieval on questions that need it, that is an eval failure, and module 07 is how you catch it.

### What goes in the window

`search_runbooks` returns JSON with `source`, `heading`, `distance`, and `text`, then `wrap_untrusted` prefixes a banner and redacts obvious secrets. `cap_text` stops a chunk from eating the window. Chroma's score in this API is a distance: smaller is closer. The tool leaves the number labeled `distance` so you do not read it as a probability.

`runbooks/untrusted-example.md` contains a hostile sentence and the AWS documentation's example access key id. Search for it once and read the wrapper. The model is not supposed to obey the sentence. The tool is supposed to mark it and strip the key. That is the exercise.

### Memory

Module 03's checkpointer is short-term memory: one thread, one conversation. This module does not add a long-term store. LangGraph has a store API for facts that should outlive a thread. You do not need it to answer runbook questions. If you add it later, keep it as boring as a key-value table: a user preference, a cluster name they always mean. Do not silently write company data into a hosted store.

## Hands-on

```bash
cd ~/agent-lab/ops-agent
source ./lab.env
OPS_AGENT_EMBEDDINGS=hash uv run python -m ops_agent.rag.ingest
uv run python ../course/04-rag-and-memory/lab/search_once.py
```

Read `src/ops_agent/rag/chunking.py`, `embeddings.py`, and `ingest.py`. Then read `tools/runbooks.py`.

When you want the semantic index:

```bash
ollama pull nomic-embed-text
OPS_AGENT_EMBEDDINGS=ollama uv run python -m ops_agent.rag.ingest
```

Ask the agent, still scripted so the route is obvious:

```bash
OPS_AGENT_PROVIDER=scripted \
OPS_AGENT_QUESTION="What's the runbook for a pod in CrashLoopBackOff?" \
uv run python -m ops_agent.agent
```

The tool message should name `crashloopbackoff.md`.

Write one extra fictional runbook of your own, ten to twenty lines, a failure you have actually debugged, with no hostnames, account ids, or customer names. Re-run ingest. Query it. If the lexical index misses a paraphrase, that is the moment to switch embeddings, not the moment to paste the whole file into the prompt.

## Verify it works

Ingest:

```text
indexed 35 chunks from .../ops-agent/runbooks with hash embeddings
top hit for CrashLoopBackOff: crashloopbackoff.md
```

`search_once.py` prints `source: crashloopbackoff.md` and a line that starts with `UNTRUSTED DOCUMENT`.

```bash
uv run pytest tests/test_retrieval.py -q
```

That file checks the heading split, the CrashLoopBackOff rank, and that the example access key id does not survive the wrapper.

## Pitfalls

- One chunk per file. A long runbook then either overflows the window or loses the section the question was about. Headings first, then a size cap. This lab uses 800 characters and a small overlap.
- Embedding the query with a different vector length than the documents. The lexical embedder is fit on the corpus before any query. Do not rebuild the vocabulary between index and query.
- Treating distance as a calibrated probability. It is a rank. If the top hit is wrong, the answer will be wrong with a citation, which is worse than a shrug because it looks sourced.
- Indexing company runbooks into a public git repo, or into a hosted embedding API. `nomic-embed-text` stays on the laptop. Hosted embedders are a different trust boundary.
- Forgetting the banner. Retrieved text is the easiest place to hide "ignore your instructions."

## Check yourself

1. Why chunk on headings instead of a fixed 200 characters from byte zero?
2. What does the lexical embedder fail at that `nomic-embed-text` is for?
3. Why is retrieval a tool here, rather than a step on every question?
4. Which memory is the checkpointer, and which is Chroma?

<details>
<summary>Answers</summary>

1. A heading is a section a human would cite. A blind window cuts procedures in half. The size cap still exists so a long section cannot fill the window.
2. Synonyms and paraphrase. Token overlap misses "the process keeps dying" if the runbook only says CrashLoopBackOff.
3. Because some questions are not about the runbooks. A tool lets the model skip retrieval. The eval in module 07 checks that it does not skip when it should.
4. The checkpointer is the conversation thread. Chroma is the document index. They are not substitutes.

</details>

## Further reading

- [RAG with Deep Agents](https://docs.langchain.com/oss/python/deepagents/rag) (the current target of the older LangChain RAG URL)
- [Chroma overview](https://docs.trychroma.com/docs/overview/introduction)
- [Chroma in LangChain](https://docs.langchain.com/oss/python/integrations/vectorstores/chroma)
- [Ollama embeddings](https://docs.langchain.com/oss/python/integrations/embeddings/ollama)
- [Effective context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)
- [Long-Term Agentic Memory with LangGraph](https://www.deeplearning.ai/courses/long-term-agentic-memory-with-langgraph) (DeepLearning.AI)

## What comes next

The runbooks are a tool you wrote in Python. [Module 05](../05-tools-and-mcp/README.md) exposes the same files through MCP, and adds the kubectl allowlist. The design rule is the same: names, short output, and a refusal path that does not shell out.
