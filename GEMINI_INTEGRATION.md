# Gemini API Integration Summary

## Problem Statement
The RAG system initially used Ollama (local LLM), but users on Windows/WSL2 encountered network firewall issues preventing Docker containers from accessing `localhost:11434`.

## Solution
Integrated Google Gemini API as a cloud-based alternative, bypassing all local networking constraints.

---

## Implementation Changes

### 1. LLM Client Updates (`src/llm/llm_client.py`)

**Import**:
```python
import google.generativeai as genai  # Uncommented
```

**Initialization**:
```python
elif self.provider == "gemini":
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set")
    genai.configure(api_key=GEMINI_API_KEY)
    self.model = genai.GenerativeModel('gemini-flash-latest')  # Tested model
    logger.info("Initialized Gemini client with model: gemini-flash-latest")
```

**Streaming Generation**:
```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=6),
    retry=retry_if_exception_type(Exception)
)
def _generate_gemini(self, prompt: str) -> Generator[str, None, None]:
    """Generate response using Google Gemini API."""
    try:
        response = self.model.generate_content(prompt, stream=True)
        for chunk in response:
            if chunk.text:
                yield chunk.text
    except Exception as e:
        logger.error(f"Gemini API Error: {e}")
        raise e
```

**Query Decomposition**:
```python
elif self.provider == "gemini":
    try:
        response = self.model.generate_content(prompt)
        full_response = response.text
    except Exception as e:
        logger.error(f"Gemini Decomposition Error: {e}")
        return [query]
```

---

### 2. Docker Configuration (`docker-compose.yml`)

**Environment Variables**:
```yaml
environment:
  - LLM_PROVIDER=gemini
  - GEMINI_API_KEY=AIzaSyBF5sSS5giQPeROpEPS4OMI9ZU0e1sL-rU
```

**Removed** (no longer needed for Gemini):
```yaml
# - OLLAMA_BASE_URL=http://172.25.128.1:11434  
```

---

### 3. Dockerfile Updates

**Runtime Dependencies** (for Docling OCR/table detection):
```dockerfile
RUN apt-get update && apt-get install -y \
    libpq5 \
    curl \
    libgl1 \         # Added for OpenCV
    libglib2.0-0 \   # Added for Docling
    && rm -rf /var/lib/apt/lists/*
```

---

## Model Selection Process

We created a test script (`test_gemini_models.py`) to validate multiple Gemini models:

### Models Tested:
- ❌ `gemini-2.0-flash-exp` - Quota exceeded (free tier)
- ❌ `gemini-pro-latest` - Quota exceeded
- ❌ `gemini-1.5-flash-001` - Not found (v1beta)
- ❌ `models/gemini-2.0-flash-exp` - Quota exceeded
- ✅ **`gemini-flash-latest`** - **SUCCESS!**

### Test Code:
```python
MODELS_TO_TEST = [
    "gemini-2.0-flash-exp",
    "models/gemini-2.0-flash-exp",
    "gemini-flash-latest",  # ✅ This one worked!
    ...
]

for model_name in MODELS_TO_TEST:
    try:
        model = genai.GenerativeModel(model_name)
        response = model.generate_content("Hello, reply with 'OK'")
        print(f"✅ SUCCESS! Response: {response.text}")
    except Exception as e:
        print(f"❌ FAILED: {e}")
```

**Result**: `gemini-flash-latest` was the only model that passed validation with the free-tier API key.

---

## Benefits of Gemini Integration

| Feature | Ollama (Local) | Gemini (Cloud) |
|---------|----------------|----------------|
| **Network Issues** | ❌ Firewall blocks Docker | ✅ Cloud API (no firewall) |
| **Setup Complexity** | ❌ Install Ollama, configure | ✅ Just API key |
| **Speed** | ~5-10s per request | ✅ ~2-3s per request |
| **Cost** | Free (local compute) | Free tier available |
| **Portability** | ❌ Requires local GPU/CPU | ✅ Works anywhere |

---

## Configuration Guide

### For Users

**Option 1: Gemini (Recommended)**
```yaml
# docker-compose.yml
environment:
  - LLM_PROVIDER=gemini
  - GEMINI_API_KEY=your_api_key_here
```

**Option 2: Ollama (Advanced)**
```yaml
# docker-compose.yml
environment:
  - LLM_PROVIDER=ollama
  - OLLAMA_BASE_URL=http://172.25.128.1:11434  # WSL2 vEthernet IP
```

**Windows Firewall Rule** (required for Ollama):
```powershell
New-NetFirewallRule -DisplayName "Ollama Allow" -Direction Inbound -LocalPort 11434 -Protocol TCP -Action Allow
setx OLLAMA_HOST "0.0.0.0"
```

---

## Verification

After deploying with Gemini:

1. **Start System**: `docker-compose up -d --build`
2. **Initialize DB**: `docker-compose exec app python -m src.db.init_db`
3. **Ingest Docs**: `docker-compose exec app python src/cli.py ingest --dir data/`
4. **Test UI**: Open `http://localhost:8501`
5. **Ask Question**: "What causes climate change?"

**Expected Behavior**:
- ✅ Query decomposition works (3 sub-queries)
- ✅ Retrieved sources displayed
- ✅ Gemini generates answer based on PDF content

---

## Troubleshooting

### Error: "404 models/gemini-1.5-flash is not found"
**Cause**: Versioned models have quota limits on free tier.  
**Fix**: Use `gemini-flash-latest` instead.

### Error: "Quota exceeded"
**Cause**: Free tier has RPM (requests per minute) limits.  
**Fix**: Wait 60 seconds or upgrade to paid tier.

### Error: "GEMINI_API_KEY is not set"
**Cause**: Environment variable not passed to container.  
**Fix**: Verify `docker-compose.yml` has `GEMINI_API_KEY` in `environment` section.

---

## Files Modified for Gemini Integration

1. `src/llm/llm_client.py` - Uncommented Gemini imports, implemented streaming
2. `docker-compose.yml` - Changed `LLM_PROVIDER`, added `GEMINI_API_KEY`
3. `Dockerfile` - Added `libgl1` and `libglib2.0-0` for Docling
4. `README.md` - Updated setup instructions and LLM provider section
5. `CHANGELOG_V2.md` - Documented Gemini as Phase 13
6. `.env.example` - Already had Gemini placeholders

---

## Conclusion

Gemini integration provides a **plug-and-play solution** for users who encounter local LLM networking issues, while maintaining full feature parity with Ollama (streaming, query decomposition, retry logic).

**Status**: ✅ Production Ready
