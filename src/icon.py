import cairosvg, cv2, numpy as np, struct, os
b='#f0e6cf'
tiny=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="10" fill="#3a0805"/>
<path fill="none" stroke="{b}" stroke-width="4.4" stroke-linejoin="round" d="M30 22 10 12V2M22 17V4M34 22 54 12V2M42 17V4"/>
<path fill="{b}" d="M32 17 58 36v4H52V60H12V40H6V36Z"/><path fill="#120304" d="M20 28H44V40H20Z"/><path fill="#ff2014" d="M28 28h8v12h-8Z"/>
<path fill="#120304" d="M16 44H48V56H16Z"/><path fill="{b}" d="M20 44h4v6h-4ZM28 44h4v6h-4ZM36 44h4v6h-4ZM44 44h4v6h-4Z"/></svg>'''
D='/home/claude/helloween/icons'; os.makedirs(D,exist_ok=True)
big,small=open('icon/icon.svg').read(),open('icon/small.svg').read(); open(D+'/helloween.svg','w').write(big)
png=lambda s,n: cairosvg.svg2png(bytestring=s.encode(),output_width=n,output_height=n)
sq=big.replace('rx="13"','rx="0"')
for n in (180,192,512): open(f'{D}/icon-{n}.png','wb').write(png(sq if n==180 else big,n))
im=[(16,png(tiny,16)),(32,png(small,32)),(48,png(big,48))]; open(f'{D}/icon-32.png','wb').write(im[1][1]); open(f'{D}/icon-16.png','wb').write(im[0][1])
h=struct.pack('<HHH',0,1,3); o=6+16*3; body=b''
for n,p in im: h+=struct.pack('<BBBBHHII',n,n,0,0,1,32,len(p),o+len(body)); body+=p
open('/home/claude/helloween/favicon.ico','wb').write(h+body)
C=np.full((220,700,3),(228,225,225),np.uint8); x=10
for n,p in im:
    a=cv2.imdecode(np.frombuffer(p,np.uint8),-1); k=a[...,3:]/255.; q=(a[...,:3]*k+228*(1-k)).astype(np.uint8); C[180:180+min(n,40),x:x+n]=q[:40]; C[10:170,x:x+160]=cv2.resize(q,(160,160),interpolation=cv2.INTER_NEAREST); x+=180
