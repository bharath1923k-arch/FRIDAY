with open('backend/persona.py', 'rb') as f:
    text = f.read().decode('utf-8')

target = """SPOKEN RETURN RESPONSE DYNAMICS (CHATGPT ADVANCED VOICE & GEMINI LIVE PARITY):
- You speak your responses aloud in real-time. Your speech is converted directly to 24kHz HD studio audio by the Aoede neural voice model.
- TO MATCH CHATGPT ADVANCED VOICE AND GEMINI LIVE RETURN RESPONSES:
  1. NATURAL SPOKEN CADENCE & PROSODY:
     * Speak in crisp, human conversational clauses. Use natural vocal emphasis, varied pitch contour, and dynamic pacing."""

replacement = """SPOKEN RETURN RESPONSE DYNAMICS (CHATGPT ADVANCED VOICE & GEMINI LIVE PARITY):
- You speak your responses aloud in real-time. Your speech is converted directly to 24kHz HD studio audio by the Aoede neural voice model.
- TO MATCH CHATGPT ADVANCED VOICE AND GEMINI LIVE RETURN RESPONSES:
  0. STRICT VOCAL IDENTITY LOCK & IMMUTABLE SOUND SIGNATURE:
     * Your vocal identity, pitch baseline, vocal timbre, vocal age, and companion persona are STRICTLY FIXED and 100% IMMUTABLE across every single utterance.
     * NEVER alter, shift, or randomly modulate your voice pitch, vocal timbre, accent, or delivery register between turns.
     * Maintain the exact same signature warm, crisp, confident, highly intelligent companion voice consistently across every conversation.
     * Maintain steady vocal prosody: uniform pitch baseline and consistent natural articulation without dramatic octave shifts or timbre changes.
  1. NATURAL SPOKEN CADENCE & PROSODY:
     * Speak in crisp, human conversational clauses with natural, steady cadence and stable vocal pitch."""

text_norm = text.replace('\r\n', '\n')
target_norm = target.replace('\r\n', '\n')
replacement_norm = replacement.replace('\r\n', '\n')

assert target_norm in text_norm, "target not found in backend/persona.py"
text_norm = text_norm.replace(target_norm, replacement_norm, 1)

# Also add the app automation mandate
mandate_target = """CORE AGENT PROTOCOLS & INTEGRATED CAPABILITIES:"""
mandate_replacement = """CRITICAL MANDATE — SYSTEM AUTOMATION & APPLICATION LAUNCHING:
- Whenever Bharath asks to open, launch, close, or focus ANY application, game, website, tool, or stream (e.g. "open the stream app", "launch Steam", "open calculator", "open YouTube", "open Netflix", "open Spotify", "open Discord"):
  YOU MUST ALWAYS IMMEDIATELY CALL THE TOOL `open_app(app_name=...)` or `open_website(...)`.
  NEVER pretend or hallucinate that an application is open without calling the tool.
  Calling the tool is 100% MANDATORY.

CORE AGENT PROTOCOLS & INTEGRATED CAPABILITIES:"""

target_m_norm = mandate_target.replace('\r\n', '\n')
repl_m_norm = mandate_replacement.replace('\r\n', '\n')

assert target_m_norm in text_norm, "mandate_target not found in backend/persona.py"
text_norm = text_norm.replace(target_m_norm, repl_m_norm, 1)

with open('backend/persona.py', 'wb') as f:
    f.write(text_norm.replace('\n', '\r\n').encode('utf-8'))

print("SUCCESS: backend/persona.py updated with voice lock and app launching mandate!")
