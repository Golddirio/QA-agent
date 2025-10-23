The latest code for Copilot.

Entrypoint:
```
python gradio_main.py
```


### Key Improvements

V2.1 [(Confluence Documentation)](https://cynapseai.atlassian.net/wiki/spaces/cynapse/pages/1114079233/09-10-25+Copilot+v2.1)

- The Copilot now supports dynamic database schema, which can be automatically requested from the metadata service.

- The new database schema is organized hierarchically using a nested document structure, resulting in the following performance improvements:

	- Product Benchmark Queries: Error rate improved from 20% → 5%

	- Hardcoded Prompts: Reduced from 128 lines → 27 lines

V2.0 [(Confluence Documentation)](https://cynapseai.atlassian.net/wiki/spaces/cynapse/pages/988184594/29-09-25+Copilot+v2.0)

- Inference Speed (Qwen3-14B-AWQ, RTX4090): 

	- Average query time reduced from 5.3s → 3.0s

	- New chat initialization time reduced from 5.8s → 4.0s

- Research Benchmark Queries: Error rate improved from 55% → 5%

- Product Benchmark Queries : Error rate improved from 85% → 20%

- LLM Context Prompt: Reduced size from 500 lines → 200 lines

- LLM calls per query: Reduced from 3 to 1

Workflow


![Workflow Diagram](./copilot_research_workflow.jpg)
