# Decisions

## M7 LLM Provider

- Selected provider: Groq.
- Previous provider: Gemini.
- Rationale: Owner selected Groq for CV analysis.
- Integration: worker calls Groq asynchronously after RabbitMQ consumption.
- Output: structured JSON validated with Pydantic.
- Reliability: bounded retries, backoff, DLQ routing, and failed-job status.
- Privacy/safety: fake CVs for testing; CV text is untrusted and prompt-injection instructions are ignored.
- Cost constraint: use the free tier only; stop if payment or a card is required.

## M7 Job Association

- A recruiter selects a job when uploading CVs.
- The selected job ID is stored on the processing job.
- Groq evaluates the CV against that job's active criteria version.
