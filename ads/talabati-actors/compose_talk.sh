#!/usr/bin/env bash
# Composite: lip-synced talk clips (base) + transparent HTML overlay (frames_png) + dialogue/narrator/music/sfx -> ad_talk.mp4
set -euo pipefail
cd "$(dirname "$0")"
T1=$(ls talk/out1/*.mp4 | head -1); T2=$(ls talk/out2/*.mp4 | head -1)
D=15
# 1) audio (separate pass: loudnorm never shares a graph with video)
ffmpeg -v error -y -i assets/ali.mp3 -i assets/voice.mp3 -i ../talabati-v4/music.wav -i sfx_talk.wav -filter_complex "\
[0:a]aresample=48000,asplit[a0][a1];\
[a0]atrim=0.25:4.35,asetpts=PTS-STARTPTS[l1];\
[a1]atrim=4.85:8.12,asetpts=PTS-STARTPTS,adelay=4100|4100[l2];\
[1:a]aresample=48000,asplit=3[n0][n1][n2];\
[n0]atrim=5.30:7.90,asetpts=PTS-STARTPTS,adelay=7450|7450[na];\
[n1]atrim=8.05:9.75,asetpts=PTS-STARTPTS,adelay=9940|9940[nb];\
[n2]atrim=9.90:13.15,asetpts=PTS-STARTPTS,adelay=11500|11500[nc];\
[l1][l2][na][nb][nc]amix=inputs=5:normalize=0,loudnorm=I=-15:TP=-2:LRA=9,aresample=48000,apad=whole_dur=$D,asplit[vo][sc];\
[2:a]aresample=48000,atrim=0:$D,volume=0.16,afade=t=in:d=0.3,afade=t=out:st=13.8:d=1.2[mu];\
[3:a]aresample=48000,apad=whole_dur=$D[fx];\
[mu][sc]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=300[mud];\
[vo][mud][fx]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.84:level=false,atrim=0:$D[a]" -map "[a]" -ac 2 mix_talk.wav
# 2) video: talk1 (push-in) + talk2 (slow pull) + black filler, overlay graphics, film grain
ffmpeg -v error -y -i "$T1" -i "$T2" -framerate 30 -i frames_png/%05d.png -i mix_talk.wav -filter_complex "\
[0:v]fps=30,tpad=stop_mode=clone:stop_duration=1,trim=0:4.1,setpts=PTS-STARTPTS,scale=w='trunc(1080*(1.30+0.12*t/4.1)/2)*2':h=-2:eval=frame,crop=1080:1920:'min(iw-1080,max(0,iw*0.458-540))':0,setsar=1[v1];\
[1:v]fps=30,tpad=stop_mode=clone:stop_duration=1,trim=0:3.3,setpts=PTS-STARTPTS,scale=w='trunc(1080*(1.08-0.06*t/3.3)/2)*2':h=-2:eval=frame,crop=1080:1920:(iw-1080)/2:(ih-1920)*0.35,setsar=1[v2];\
color=black:s=1080x1920:r=30:d=7.6,setsar=1[v3];\
[v1][v2][v3]concat=n=3:v=1:a=0,eq=contrast=1.04:saturation=1.06[base];\
[base][2:v]overlay=0:0:format=auto,noise=alls=4:allf=t,format=yuv420p[o]" \
  -map "[o]" -map 3:a -t $D -r 30 -c:v libx264 -crf 20 -maxrate 10M -bufsize 20M -preset medium -c:a aac -b:a 192k -movflags +faststart ad_talk.mp4
ffprobe -v error -show_entries stream=codec_type,duration -of csv=p=0 ad_talk.mp4
