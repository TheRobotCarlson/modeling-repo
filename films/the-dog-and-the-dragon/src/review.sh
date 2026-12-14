#!/bin/sh
# Compact single-file screening copy. The master is bit-for-bit recoverable with make restore.
set -eu
mkdir -p build
for pass in 1 2
do
    if [ "$pass" = 1 ]
    then
        set -- -an -sn -f null /dev/null
    else
        set -- -map 0:a -map 0:s -ac 1 -ar 32000 -c:a aac -b:a 54k -c:s copy -movflags +faststart output/review.mp4
    fi
    ffmpeg -loglevel error -y -i output/The-Dog-and-the-Dragon-v2.mp4 -map 0:v:0 -c:v libx264 -threads 4 -filter_threads 1 -vf 'scale=512:288:flags=lanczos' -preset medium -tune animation -g 90 -b:v 205k -pass "$pass" -passlogfile build/review -pix_fmt yuv420p "$@"
done
