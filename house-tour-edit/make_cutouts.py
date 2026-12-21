"""Person cut-outs (alpha webm) for text-behind-person moments. Needs mediapipe + seg.tflite."""
import mediapipe as mp, numpy as np, cv2, subprocess, sys
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
FPS=30
WINDOWS={"cutA":(53.3,56.03,0.0),"cutB":(63.2,65.78,3.3),"cutC":(38.85,41.8,0.0)}  # start, end, freeze-hold seconds
opts=vision.ImageSegmenterOptions(base_options=mpp.BaseOptions(model_asset_path=sys.argv[1]),running_mode=vision.RunningMode.IMAGE,output_confidence_masks=True,output_category_mask=False)
seg=vision.ImageSegmenter.create_from_options(opts)
cap=cv2.VideoCapture("raw.mp4")
for name,(a,b,hold) in WINDOWS.items():
    f0=int(round(a*FPS)); f1=int(round(b*FPS)); n=f1-f0
    cap.set(cv2.CAP_PROP_POS_FRAMES,f0)
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgba","-s","464x832","-r",str(FPS),"-i","-","-c:v","libvpx-vp9","-pix_fmt","yuva420p","-auto-alt-ref","0","-crf","26","-b:v","0",f"{name}.webm"],stdin=subprocess.PIPE)
    prev=None; last=None
    for i in range(n):
        ok,img=cap.read()
        if not ok: break
        rgb=cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
        m=seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb)).confidence_masks[0].numpy_view().squeeze().astype(np.float32)
        al=np.clip((m-0.45)/0.25,0,1)
        al=cv2.erode(al,np.ones((3,3),np.uint8),iterations=1)
        al=cv2.GaussianBlur(al,(5,5),0)
        if prev is not None: al=0.65*al+0.35*prev
        prev=al
        out=np.dstack([rgb,(al*255).astype(np.uint8)])
        last=out; p.stdin.write(out.tobytes())
    for _ in range(int(hold*FPS)): p.stdin.write(last.tobytes())
    p.stdin.close(); p.wait()
    # preview frame at mid
    print(name,n,"frames")
