"""Step 2: generate 8 bars of music with MIDI-GPT (small model) and save a MIDI file.

Run:  .venv/bin/python step2_first_music.py
Needs: Hugging Face access to Metacreation/MIDI-GPT (accept the licence on the model page,
then `.venv/bin/hf auth login` once with your read token).
"""
from midigpt import Score, Track, Bar
from midigpt.inference import InferenceEngine, GenerationRequest, InferenceConfig, TrackPrompt

engine = InferenceEngine.from_pretrained("yellow_small")

# one empty melodic track, 8 bars
score = Score(tracks=[Track(bars=[Bar() for _ in range(8)])])

result = engine.session(
    score,
    GenerationRequest(
        tracks=[TrackPrompt(id=0, bars=list(range(8)), autoregressive=True)],
        config=InferenceConfig(model_dim=8, mask_mode="attention", temperature=1.0),
    ),
).run()

notes_per_bar = [len(b.notes) for b in result.tracks[0].bars]
print("notes in each bar:", notes_per_bar)
result.to_midi("first_music.mid")
print("saved first_music.mid (open it in GarageBand to listen)")
