# AutoClip Gemini Edition — Review Report

## What changed
- Fresh-install legacy LLM defaults now select `gemini`.
- Fresh-install default analysis model is `gemini-3.8-flash`, consistent with this source package's existing Gemini provider catalog.
- Legacy settings migration uses Gemini as the default provider when no provider has been saved.
- `env.example` now shows Google AI Studio configuration:
  - `LLM_PROVIDER=gemini`
  - `API_GEMINI_API_KEY=...`
  - `API_MODEL_NAME=gemini-3.8-flash`
- Added `docs/GOOGLE_AI_STUDIO_SETUP_ID.md` with Indonesian setup and migration instructions.
- Existing Gemini native transport implementation and tests were retained.
- Existing saved provider settings are not overwritten automatically. Users with an existing DashScope/OpenAI configuration must select Gemini in Settings and save it, or remove/update the old explicit provider configuration themselves.

## Preserved features
Subtitle/SRT handling, Golden Moments pipeline, scoring, clustering, FFmpeg cutting/rendering, face/speaker framing, tracking, 9:16 output, upload, preview and export code were not removed or replaced.

Gemini is the default language/vision analysis provider. Audio transcription and image/cover generation remain separately configurable features; this package does not falsely route those workloads through Gemini when the existing pipeline uses dedicated ASR/image providers.

## Verification performed
- Python syntax compilation: passed for the changed backend Python files.
- Provider config regression test:
  - `test_fresh_install_defaults_to_google_ai_studio_gemini`: **1 passed**
- `test_llm_provider_config.py`: **10 passed, 2 failed to import API test fixtures** because the review runtime lacks `pysrt`. The reported exception is `ModuleNotFoundError: No module named 'pysrt'`, not an assertion failure in the Gemini changes.
- `test_gemini_native_transport.py` could not be collected for the same missing `pysrt` dependency.
- Full backend suite has not been run to completion in this review environment.

## Important setup note
Create a key at https://aistudio.google.com/apikey, add it to `.env` as `API_GEMINI_API_KEY`, and restart the backend. If the application already has a saved provider choice, change it in **Settings → Providers & Models** and save. A saved provider takes precedence over `.env`.
