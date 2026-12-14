"""Generate the English narration using Pocket TTS's built-in voice presets."""

from pathlib import Path
import numpy as np
import torch
from pocket_tts import TTSModel
import pocket_tts, time, sys, soundfile as sf, re

torch.set_num_threads(4)
torch.set_num_interop_threads(1)
home = Path("assets/pocket").resolve()


def model():
    source = (Path(pocket_tts.__file__).parent / "config/english.yaml").read_text()
    source = re.sub(
        r"^weights_path: .*", "weights_path: " + str(home / "model.safetensors"), source, flags=re.M
    )
    source = re.sub(r"tokenizer_path: .*", "tokenizer_path: " + str(home / "tokenizer.json"), source)
    settings = home / "local.yaml"
    settings.write_text(source)
    return TTSModel.load_model(config=settings, temp=0.46, sampler_decode_steps=3)


parts = {"N": "bill_boerst", "P": "george", "D": "jean"}
if __name__ == "__main__":
    m = model()
    states = {
        k: m.get_state_for_audio_prompt(home / "voices" / (name + ".safetensors"))
        for k, name in parts.items()
    }
    Path("voices").mkdir(exist_ok=True)
    for ln in open("story.txt"):
        if not ln.strip() or ln.startswith("#"):
            continue
        shot, key, _, seed, line = ln.strip().split(maxsplit=4)
        out = Path("voices") / (shot + ".flac")
        if len(sys.argv) > 1 and shot not in sys.argv[1:]:
            continue
        if len(sys.argv) == 1 and out.exists():
            continue
        torch.manual_seed(int(seed))
        t = time.time()
        y = m.generate_audio(states[key], line).numpy().reshape(-1)
        v = np.where(np.abs(y) > max(0.002, 0.015 * np.max(np.abs(y))))[0]
        if len(v):
            y = y[max(0, v[0] - 1800) : v[-1] + 2900]
        y = y / max(1, np.max(np.abs(y)) * 1.025)
        y[:240] *= np.linspace(0, 1, 240)
        y[-480:] *= np.linspace(1, 0, 480)
        print(shot, round(len(y) / m.sample_rate, 2), "sec, cost", round(time.time() - t, 1), flush=True)
        sf.write(out, y, m.sample_rate, subtype="PCM_16")
