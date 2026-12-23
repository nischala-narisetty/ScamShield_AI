# ScamShield AI — Architecture Overview

```mermaid
flowchart LR
    U["User Browser (Next.js 15)"] -->|"Auth / RLS CRUD"| SB["Supabase Auth + PostgreSQL (RLS)"]
    U -->|"REST + Bearer JWT"| API["FastAPI Backend"]
    API -->|"Verify JWT & RLS-scoped writes"| SB
    API --> NLP["Text Preprocessor & Lang Detector (EN / TE / Roman TE / Mixed)"]
    NLP --> ML["ScamClassifier (TF-IDF + LogReg / Rule Fallback)"]
    NLP --> IND["Bilingual Indicator Engine (EN + TE + Defensive Context)"]
    API --> URL["Static URL Parser + Brand Lookalike Detector"]
    URL -->|"Optional server-side"| GSB["Google Safe Browsing API v4"]
    API --> CHAT["Chat Service"]
    CHAT -->|"Optional LLM_API_KEY"| LLM["OpenAI-Compatible LLM"]
    CHAT -->|"Fallback"| LOCAL["Transparent Local Safety Intent Engine"]
```

## Security Boundaries

1. **Client never sees secrets**: `SUPABASE_SERVICE_ROLE_KEY`, `GOOGLE_SAFE_BROWSING_API_KEY`, and `LLM_API_KEY` exist only in `backend/.env`.
2. **Row Level Security (RLS)**: Every table (`profiles`, `scans`, `chat_sessions`, `chat_messages`, `feedback`, `saved_reports`) enforces `auth.uid() = user_id` (or `id` on `profiles`).
3. **SSRF protection**: Static parsing is used by default. Optional redirect inspection (`ENABLE_SAFE_REDIRECT_CHECK=true`) blocks localhost, private ranges, link-local metadata (`169.254.169.254`), and non-HTTP/HTTPS schemes.
4. **Input & Rate Guards**: Pydantic length limits (`MAX_MESSAGE_LENGTH=4000`, `MAX_URL_LENGTH=2048`), 1 MB body cap, in-memory per-IP rate limiting, security response headers.
5. **Privacy-by-design**: `profiles.store_raw_messages` lets users persist analysis scores/explanations without storing raw message text.
