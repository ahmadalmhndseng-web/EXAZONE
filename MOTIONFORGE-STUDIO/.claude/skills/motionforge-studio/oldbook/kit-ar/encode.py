import subprocess,shutil,sys
out=sys.argv[1]; big='4k' in out or 'final' in out
try: import imageio_ffmpeg; ff=shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe()
except ImportError: ff='ffmpeg'
subprocess.run([ff,'-y','-loglevel','error','-framerate','24','-i','frames/%05d.jpg','-i','mix.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=11','-ar','48000','-c:v','libx264','-crf','18','-maxrate','45M' if big else '16M','-bufsize','70M' if big else '24M','-pix_fmt','yuv420p','-vf','scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-c:a','aac','-b:a','256k','-movflags','+faststart',out],check=True); print(out,'ok')
