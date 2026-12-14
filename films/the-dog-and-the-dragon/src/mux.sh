#!/bin/sh
set -eu
mkdir -p output
cp build/english.srt output/The-Dog-and-the-Dragon-v2.srt
ffmpeg -y -v error -i build/mix.wav -af 'aresample=48000,alimiter=limit=0.862:attack=5:release=75:level=0:latency=1' -c:a aac -b:a 160k build/score-and-narration.m4a
ffmpeg -v error -y -f concat -safe 0 -i build/files.txt -i build/score-and-narration.m4a -i build/english.srt -i build/chapters.txt -i build/title.jpg \
 -map 0:v -map 1:a -map 2:s -map 4:v -map_chapters 3 -map_metadata 3 \
 -metadata:s:v:0 handler_name="The Dog and the Dragon" \
 -metadata:s:a:0 language=eng -metadata:s:a:0 handler_name="English narration and score" \
 -metadata:s:s:0 language=eng -metadata:s:s:0 handler_name="English" \
 -c:v copy -c:a copy -c:s mov_text -disposition:s:0 0 -disposition:v:0 default -disposition:v:1 attached_pic \
 -movflags +faststart -video_track_timescale 30000 output/The-Dog-and-the-Dragon-v2.mp4
