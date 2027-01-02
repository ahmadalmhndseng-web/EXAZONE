import subprocess,shutil
try: import imageio_ffmpeg; ff=shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe()
except ImportError: ff='ffmpeg'
subprocess.run([ff,'-y','-loglevel','error','-framerate','24','-i','frames/%05d.jpg','-i','mix.wav','-af','loudnorm=I=-15:TP=-1.5:LRA=11','-ar','48000','-c:v','libx264','-crf','19','-maxrate','16M','-bufsize','24M','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','video.mp4'],check=True); print('video.mp4 ok')
