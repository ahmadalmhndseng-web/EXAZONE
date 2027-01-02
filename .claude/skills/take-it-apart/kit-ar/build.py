import base64,subprocess,os,sys,re
subprocess.run("npx esbuild src/main.js --bundle --minify --format=iife --outfile=out/app.js --log-level=warning",shell=True,check=True)
AR='U+20-7E,U+AB,U+B0,U+BB,U+600-6FF,U+200C-200F,U+2013,U+2014,U+2019,U+2026'
def font(n,f,w,u=AR):  # all layout features stay in: without them Arabic letters do not join
    p=f'fonts/{f}.woff2'
    if not os.path.exists(p): subprocess.run([sys.executable,'-m','fontTools.subset',f'fonts/{f}.ttf',f'--unicodes={u}','--layout-features=*','--flavor=woff2',f'--output-file={p}'],check=True)
    return f"@font-face{{font-family:{n};src:url(data:font/woff2;base64,{base64.b64encode(open(p,'rb').read()).decode()}) format('woff2');font-weight:{w}}}"
h=open('src/page.html',encoding='utf-8').read()
fonts=font('Changa','Changa','200 900')+font('PlexAr','PlexAr-Regular','400')+font('PlexAr','PlexAr-Medium','500')+font('PlexAr','PlexAr-SemiBold','600')
fonts+=font('"Big Shoulders Stencil"','BigShouldersStencil','100 900','U+20-7E')  # markings painted on the machine
h=h.replace('/*FONTS*/',fonts).replace('/*JS*/',open('out/app.js',encoding='utf-8').read().replace('</script','<\\/script'))
open('out/index.html','w',encoding='utf-8').write(h);print(len(h)//1024,'KB')
n=re.search(r"whatsapp:\s*'(\d*)'",h)
if not n or not n[1].strip('0') or len(n[1])<10 or n[1][0]=='0': print('NOT READY FOR A CLIENT: put a real WhatsApp number in SITE in src/page.html, with the country code and no zeros in front')
