import base64,subprocess,os,sys
subprocess.run("npx esbuild src/main.js --bundle --minify --format=iife --outfile=out/app.js --log-level=warning",shell=True,check=True)
import glob
def font(n,f,w):
    p=f'fonts/{f}.woff2'
    if not os.path.exists(p): subprocess.run([sys.executable,'-m','fontTools.subset',f'fonts/{f}.ttf','--unicodes=U+20-7E,U+B0,U+2019','--flavor=woff2',f'--output-file={p}'],check=True)
    return f"@font-face{{font-family:{n};src:url(data:font/woff2;base64,{base64.b64encode(open(p,'rb').read()).decode()}) format('woff2');font-weight:{w}}}"
h=open('src/page.html').read()
fonts=font('"Big Shoulders Stencil"','BigShouldersStencil','100 900')+font('Plex','IBMPlexSans','100 700')
fonts+=fonts.split('}')[0].replace('"Big Shoulders Stencil"','Stencil')+'}'
kit=open('skill.md').read() if os.path.exists('skill.md') else 'kit'
h=h.replace('/*FONTS*/',fonts).replace('/*JS*/',open('out/app.js').read().replace('</script','<\\/script')).replace('/*KIT*/',kit.replace('</script','<\\/script'))
if kit=='kit': h=h.replace('</style>','#copy{display:none}</style>',1)  # no skill.md here, so nothing to copy
open('out/index.html','w').write(h);print(len(h)//1024,'KB')
