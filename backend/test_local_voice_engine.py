"""End-to-End WebSocket Test for Local Ollama Engine, Faster-Whisper STT, and Kokoro TTS."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asyncio
import json
import websockets
import numpy as np
from backend.local_tts_service import tts_engine
from scipy.signal import resample_poly

async def test_local_turns():
    uri = 'ws://127.0.0.1:8000/ws?engine=ollama&lang=en'
    print(f'Connecting to {uri}...')
    async with websockets.connect(uri) as ws:
        # Step 1: Test Typed Text Input 'hii'
        print('\n--- [TEST 1: TYPED TEXT TURN: "hii"] ---')
        await ws.send(json.dumps({'type': 'text', 'text': 'hii'}))
        
        reply_tokens = []
        audio_chunks_received = 0
        total_audio_bytes = 0

        while True:
            msg = await asyncio.wait_for(ws.recv(), timeout=30.0)
            if isinstance(msg, bytes):
                audio_chunks_received += 1
                total_audio_bytes += len(msg)
            else:
                data = json.loads(msg)
                mtype = data.get('type')
                if mtype == 'transcript' and data.get('role') == 'friday':
                    tok = data.get('text', '')
                    reply_tokens.append(tok)
                    print(tok, end='', flush=True)
                elif mtype == 'turn_complete':
                    print('\n[Turn Complete]')
                    break
                elif mtype in ('speaking_started', 'emotion_state'):
                    pass
                else:
                    print(f'[{mtype}]', end=' ', flush=True)

        full_reply = ''.join(reply_tokens).strip()
        print(f'\nText Reply: {full_reply}')
        print(f'Received {audio_chunks_received} Kokoro TTS audio chunks ({total_audio_bytes} bytes).')
        assert full_reply, 'Expected non-empty reply from local LLM'
        assert total_audio_bytes > 0, 'Expected Kokoro TTS audio bytes'
        print('>>> TEST 1 PASSED: Local LLM responded and Kokoro TTS spoke!')

        # Step 2: Test Spoken Voice Input
        print('\n--- [TEST 2: SPOKEN VOICE TURN: "can you hear me"] ---')
        # Generate 16kHz speech PCM using Kokoro
        pcm_24k = tts_engine.synthesize_to_pcm16_bytes('can you hear me')
        s24 = np.frombuffer(pcm_24k, dtype=np.int16).astype(np.float32) / 32768.0
        s16 = resample_poly(s24, 2, 3)
        raw_pcm16 = (s16 * 32768.0).astype(np.int16).tobytes()

        # Stream audio chunks (512 samples = 1024 bytes per frame)
        chunk_size = 1024
        for i in range(0, len(raw_pcm16), chunk_size):
            await ws.send(raw_pcm16[i:i+chunk_size])
            await asyncio.sleep(0.02)

        # Send silence frames to trigger VAD end-of-speech
        silence_frame = b'\x00' * chunk_size
        for _ in range(16):
            await ws.send(silence_frame)
            await asyncio.sleep(0.02)

        await ws.send(json.dumps({'type': 'turn_end'}))

        user_transcript = None
        friday_voice_reply = []
        voice_audio_bytes = 0

        while True:
            msg = await asyncio.wait_for(ws.recv(), timeout=35.0)
            if isinstance(msg, bytes):
                voice_audio_bytes += len(msg)
            else:
                data = json.loads(msg)
                mtype = data.get('type')
                if mtype == 'transcript':
                    if data.get('role') == 'user':
                        user_transcript = data.get('text', '')
                        print(f'\n[User Voice Transcribed]: "{user_transcript}"')
                    elif data.get('role') == 'friday':
                        tok = data.get('text', '')
                        friday_voice_reply.append(tok)
                        print(tok, end='', flush=True)
                elif mtype == 'turn_complete':
                    print('\n[Voice Turn Complete]')
                    break
                elif mtype in ('speaking_started', 'emotion_state'):
                    pass
                else:
                    print(f'[{mtype}]', end=' ', flush=True)

        full_voice_reply = ''.join(friday_voice_reply).strip()
        print(f'\nFriday Spoken Reply: {full_voice_reply}')
        print(f'Voice reply Kokoro audio bytes: {voice_audio_bytes}')
        assert user_transcript, 'Expected Faster-Whisper to transcribe user speech'
        assert full_voice_reply, 'Expected Friday to respond to spoken voice'
        assert voice_audio_bytes > 0, 'Expected Kokoro TTS to synthesize spoken answer'
        print('>>> TEST 2 PASSED: Faster-Whisper transcribed voice, Ollama answered, Kokoro synthesized speech!')

if __name__ == '__main__':
    asyncio.run(test_local_turns())
