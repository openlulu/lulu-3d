set -e
sh run preview.py movie
ffmpeg -loglevel error -y -framerate 10 -i frames/%03d.png -pix_fmt yuv420p -c:v libx264 -crf 15 -movflags +faststart preview.mp4
