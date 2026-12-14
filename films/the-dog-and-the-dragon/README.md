# The Dog and the Dragon

![The dog looking across the hills as the dragon passes](poster.jpg)

An animated adaptation of Brandon Sanderson’s story, based on the supplied transcript. This second cut follows the little dog from the hilltop to the farmhouse hearth. It ends at the first “The end.”

[Watch or download the compact review copy](output/review.mp4) · [English subtitles](output/The-Dog-and-the-Dragon-v2.srt) · [Narration and timing](story.txt) · [First-cut artwork](artwork/v1/)

The master runs **5 min 45.4 s**. It contains 10,362 frames at 1280 × 720 and 30 fps, stereo AAC audio, 105 optional English captions and seven chapter markers.

## Restore the master

Run this in the film directory with Python 3. No media packages are needed.

```sh
python3 src/restore.py
```

This joins the 12 numbered files in [output/master](output/master), checks the SHA-256 digest and writes `output/The-Dog-and-the-Dragon-v2.mp4`. The script leaves any different local cut in place. Move that file aside to restore the archived cut.

## Edit the film

The painted backgrounds and transparency-preserving cel sheets are in [cels](cels). Motion uses successive poses, sometimes held for several frames. The camera, props and character positions run at 30 fps. The dog’s gallop and dragon’s wingbeat each have twelve poses. A few cycles are reused across shots.

| To change | Edit |
| --- | --- |
| Spoken lines, pauses and take seeds | [story.txt](story.txt), then the corresponding mono 24 kHz FLAC in [voices](voices) |
| Character movement, spatial relationships and cue timing within a shot | [src/film.py](src/film.py) |
| Cel extraction, wheels, rope, lettering, rain and water | [src/cels.py](src/cels.py) |
| Clip timing and chapter boundaries | [src/plan.py](src/plan.py) |
| Transitions and frame ranges | [src/render.py](src/render.py) |
| Music, effects and mix | [src/score.py](src/score.py) and [src/soundtrack.py](src/soundtrack.py) |
| Subtitle layout | [src/captions.py](src/captions.py) |

## Rebuild from source

Run the following from this directory on Debian or Ubuntu with Python 3.12. For a different sound bank, set `SOUNDFONT` to a compatible General MIDI SF2 file. The bundled voice clips are sufficient for a complete render.

```sh
sudo apt-get install ffmpeg make libfluidsynth3 timgm6mb-soundfont libsndfile1
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make preview
make all JOBS=4
make check
```

`make preview` writes sample frames to `build/view-*.jpg`. `make all` regenerates the timeline, score, mix, video and subtitles. It overwrites the local master and SRT. The numbered archive stays unchanged. `make check` decodes the result and checks frame count, chapter count and audio sync.

For a quick look at a single pose or a change to the barn sequence, use the shot key or a zero-based frame number. After one complete build, you can also render selected chunks and remux the edit. Use a full build after any duration change.

```sh
python src/render.py frames water 6710 jump
python src/render.py 8 9 10
sh src/mux.sh
make review
```

## Record another take

Each row of the script has a shot key, speaker, pause in seconds, random seed and text. N is the narrator, P the little dog and D the other dogs. The voices are synthetic English presets from Pocket TTS. To use your own recording, replace the corresponding FLAC and run `make all`.

To synthesize a new take, install the optional dependencies and fetch the model and preset weights. This requires a network connection and Python 3.12. The export used CPU PyTorch 2.15.0. The `check.py` step compares a transcription with the script. Its first run downloads a Whisper model unless you set `ASR_MODEL` to an existing compatible directory.

```sh
python -m pip install -r requirements-voice.txt
python src/models.py
python src/record.py flight
python src/check.py flight
make all
```

## Credits

Story by Brandon Sanderson. Abridged narration, generated illustrations, cel animation, original score and effects prepared for this fan adaptation. Cormorant Garamond is included under its [SIL Open Font License](fonts/OFL.txt). The render uses the TimGM6mb sound bank supplied separately by the operating system.
