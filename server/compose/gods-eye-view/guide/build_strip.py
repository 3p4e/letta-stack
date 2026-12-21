from PIL import Image, ImageDraw, ImageFont
F=lambda s,b=False: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'%('-Bold' if b else ''),s)
W,H=560,350; PAD=14
panels=[
 ('1  AISStream (ships)','shots/aisstream.png',[(250,100,'1'),(203,678,'2')],
  ["1  Banner: the free WebSocket API ends 31 Dec 2026.","    Existing keys stop working after that.","2  Only way on: Join AISHub (needs your own AIS receiver).","    No key = no ships layer. Skip unless you build a receiver."]),
 ('2  Cesium ion (3D globe)','shots/cesium.png',[(640,393,'1'),(433,437,'2'),(652,279,'3')],
  ["1  ion.cesium.com/signup: type your email,","2  click Next (or 3 = sign up with Google).","    Then Access Tokens > Create token (defaults).","    Copy it -> variable CESIUM_ION_TOKEN."]),
 ('3  TomTom (traffic)','shots/tomtom.png',[(1183,40,'1')],
  ["1  Sign in / register at developer.tomtom.com.","    Dashboard > Keys > create key, tick Traffic API.","    Copy it -> variable TOMTOM_API_KEY."]),
 ('4  Mapillary (street photos)','shots/mapillary.png',[(123,558,'1')],
  ["1  Get an access token (log in with Facebook/email),","    register an application, copy the Client Token.","    -> variable MAPILLARY_CLIENT_TOKEN."]),
]
canvas=Image.new('RGB',((len(panels)+1)*(W+PAD)+PAD,505),(18,22,30)); d=ImageDraw.Draw(canvas)
d.text((PAD,12),"God's Eye View: getting the API keys (screenshots of the public sign-up pages, red numbers = what to click)",font=F(18,True),fill=(255,255,255))
x=PAD
for title,path,marks,lines in panels:
    im=Image.open(path).convert('RGB'); sx=W/im.width; im=im.resize((W,int(im.height*sx))).crop((0,0,W,H)); g=ImageDraw.Draw(im)
    for mx,my,n in marks:
        cx,cy=int(mx*sx),int(my*sx); g.ellipse((cx-15,cy-15,cx+15,cy+15),outline=(255,40,40),width=4); g.ellipse((cx-11,cy-11,cx+11,cy+11),fill=(255,40,40)); g.text((cx-5,cy-9),n,font=F(15,True),fill=(255,255,255))
    canvas.paste(im,(x,50)); d.rectangle((x,50,x+W,50+H),outline=(90,100,120),width=2)
    d.text((x,50+H+8),title,font=F(16,True),fill=(120,220,255)); yy=50+H+34
    for l in lines: d.text((x,yy),l,font=F(13),fill=(230,230,230)); yy+=20
    x+=W+PAD
d.rectangle((x,50,x+W,50+H),fill=(30,36,50),outline=(90,100,120),width=2)
d.text((x+12,60),"hPanel (schematic: login is behind a bot check,",font=F(13),fill=(255,200,120)); d.text((x+12,78),"so I could not screenshot it)",font=F(13),fill=(255,200,120))
yy=115
for i,t in enumerate(["hpanel.hostinger.com","VPS  >  srv1231216","Docker  >  Docker Manager","Project: gods-eye-view  >  Edit","Environment: add VARIABLE=value","Deploy / Redeploy  (wait ~2 min)"],1):
    d.rounded_rectangle((x+20,yy,x+W-20,yy+36),radius=8,fill=(45,55,78),outline=(120,140,180)); d.ellipse((x+28,yy+6,x+52,yy+30),fill=(255,40,40)); d.text((x+34,yy+8),str(i),font=F(14,True),fill=(255,255,255)); d.text((x+64,yy+9),t,font=F(15),fill=(240,240,240)); yy+=48
d.text((x,50+H+8),"5  Put the keys on the server",font=F(16,True),fill=(120,220,255))
for j,l in enumerate(["Keep every existing line; add yours as new lines:","CESIUM_ION_TOKEN=...   TOMTOM_API_KEY=...","MAPILLARY_CLIENT_TOKEN=...   OPENSKY_CLIENT_ID=...","Never paste keys in chat or in the repository."]): d.text((x,50+H+34+20*j),l,font=F(13),fill=(230,230,230))
canvas.save('GEV_keys_setup_strip.png')
