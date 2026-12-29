# התמונות של "שם טוב": צילומים אמיתיים מטיולי העמותה, בלילה סגול אחד, ורק האור נשאר זהוב.
# המקורות במחשב של עידן (Downloads\טיולים). לאתר עולות רק התמונות החתוכות, בלי פנים ובלי לוחיות. בלי AI
import os,glob,cv2,numpy as np
SRC='/mnt/user-data/uploads/טיולים/';FIRE=(.18,.42,.5);H='/home/claude/heritage_img/src/';OUT='img/ph'
F=dict(fall='20220519_153646',roots='20220519_171627',wall='20220327_150659',tree='IMG-20260124-WA0079',tree2='20220106_150345',horse='20220526_192334',cow='20251217_163341',dead='20230718_055227',dead2='20260708_175440',field='20211029_150132',valley='20230519_164031',tunnel='20230616_110815',stones='20240117_194842',rocks='20261022_162729',fire='IMG-20250118-WA0010',fire2='IMG-20261023-WA0003',bon='20250515_190857',log='20240117_231016',shadow='20240404_223143',sea='20250708_183715',sea2='20250723_181940',sunsea='20250723_193243',beach='20230407_135050',red='20250925_183409',hor='20250925_183354',cliff='20250926_091207',cliff2='20260604_123616',book='20260604_070755',stream='20260824_060429',pool='20260405_110319',road='IMG-20240119-WA0022',down='IMG-20240726-WA0034',night='IMG-20240727-WA0011',crack='IMG-20241123-WA0040',mt='IMG-20250125-WA0046',camels='IMG-20260605-WA0153',cloud='IMG_1965',camp='20230811_061940',one='DJI_20261112201729_0039_D',fork='DJI_20261112163821_0037_D',wadi='DJI_20261112163450_0029_D',forest='20260212_100208',mud='20260104_100119',cup='20261022_083204',dune='20250513_221245',cactus='20220519_171031')
path=lambda k:H+'WA0032_HD.jpg' if k=='moon' else H+'WA0036_HD.jpg' if k=='convoy' else [p for p in glob.glob(SRC+F[k]+'.*')][0]
_c={}
def load(k):
    if k not in _c:
        m=cv2.imdecode(np.fromfile(path(k),np.uint8),cv2.IMREAD_COLOR)           # cv2 מסובב לפי EXIF
        s=2400/max(m.shape[:2]);_c[k]=cv2.resize(m,None,fx=s,fy=s,interpolation=cv2.INTER_AREA) if s<1 else m
    return _c[k]
G=np.array([[0,14,14,42],[.18,34,30,82],[.42,86,74,140],[.68,172,150,190],[.88,236,216,214],[1,255,246,224]],float)
def grade(m,gold=None,lift=1.,keep=1.):
    a=m[...,::-1].astype(np.float32)/255;L=a@np.array([.3,.55,.15],np.float32)
    lo,hi=np.percentile(L,(1,99.3));L=np.clip((L-lo)/max(hi-lo,.12),0,1)**(1.12/lift)
    T=np.stack([np.interp(L,G[:,0],G[:,i]) for i in (1,2,3)],-1).astype(np.float32)/255
    h=cv2.cvtColor(a,cv2.COLOR_RGB2HSV);w=np.clip((h[...,1]-.42)/.3,0,1)*np.clip((h[...,2]-.45)/.3,0,1)*((h[...,0]<52)|(h[...,0]>348))*keep
    w=cv2.GaussianBlur(w.astype(np.float32),(0,0),m.shape[1]/260)[...,None]
    warm=np.clip(a*np.array([1.06,.98,.8],np.float32),0,1);o=T*(1-w)+warm*w
    y,x=np.mgrid[0:m.shape[0],0:m.shape[1]].astype(np.float32);W=m.shape[1]
    if gold:                                   # אור זהוב אחד, על מה שכבר מאיר בתמונה
        gx,gy,r=gold;d=np.exp(-(((x/W-gx)**2+(y/W-gy*m.shape[0]/W)**2)/(2*(r/2)**2)))[...,None];o=np.clip(o*(1-d*.55)+d*.55*np.clip(L[...,None]*np.array([1.5,1.05,.44],np.float32)+np.array([.12,.05,0],np.float32),0,1)*1.0,0,1)
    v=1-.42*np.clip((((x/W-.5)/.62)**2+((y/m.shape[0]-.5)/.72)**2)-.35,0,1)[...,None]
    return (np.clip(o*v,0,1)*255).astype(np.uint8)[...,::-1]
def cut(k,x,y,w,ar=16/9,W=960):
    m=load(k);HH,WW=m.shape[:2];pw=int(w*WW);ph=int(pw/ar);x0=int(x*WW);y0=int(y*HH)
    if ph>HH: ph=HH;pw=int(ph*ar)
    x0=min(max(0,x0),WW-pw);y0=min(max(0,y0),HH-ph);return cv2.resize(m[y0:y0+ph,x0:x0+pw],(W,round(W/ar)),interpolation=cv2.INTER_AREA if pw>W else cv2.INTER_CUBIC)
# שם: (צילום, x, y, רוחב, אור זהוב, בהירות)
P={'regel':('shadow',0,.1,1,None,1.1),'regel-1':('rocks',.1,.5,.9,(.6,.45,.35)),'regel-2':('fire2',.05,.3,.85),'regel-3':('book',0,.3,1,(.62,.5,.3)),
'derech':('fork',.05,.05,.95,(.5,.55,.4)),'even':('fall',0,.5,1,(.5,.75,.3)),'sira':('sea',0,.05,1,(.7,.32,.3)),'gedi':('crack',.05,.42,.85,(.62,.6,.25)),'arubba':('moon',.25,0,.75,(.52,.25,.22)),'dama':('dead',0,.12,.68,(.2,.3,.3)),'ilan':('tree',.02,0,.9,(.4,.25,.35)),'chamor':('stones',.15,.1,.8,(.65,.55,.2)),'shual':('stream',0,.42,1,(.5,.5,.3)),'zuz':('hor',0,.28,.62,(.8,.4,.3)),'adam':('red',0,.45,1),'chanuka':('fire',0,.2,1),'bira':('bon',0,.08,1),'uman':('wadi',.02,.42,.62,(.5,.3,.35)),'gachelet':('log',.12,.35,.75),'chometz':('one',.2,.1,.65,(.38,.45,.2)),'munbaz':('cloud',.2,.1,.8,(.8,.4,.35)),
'choni':('tree2',.22,0,.6,(.5,.5,.4)),'tav':('night',0,0,1,(.3,.36,.3)),'gamzu':('rocks',.35,.35,.6,(.4,.5,.4)),'kli':('cup',.15,.5,.8,(.45,.6,.2)),'bruria':('book',0,.42,1,(.5,.4,.4)),'hafuch':('sunsea',0,.4,1),'egel':('cow',0,.42,1,(.25,.45,.25)),'ukva':('one',.05,.02,.95,(.47,.5,.2)),'rachel':('valley',0,.18,.68,(.4,.5,.4)),'shabat':('sea2',0,.1,1,(.26,.55,.3)),'sachak':('wall',.05,.2,.9,(.5,.45,.4)),'achnai':('fall',0,.12,1,(.5,.5,.3)),'mashiach':('dead2',0,.38,1,(.35,.45,.4)),'kerem':('field',.3,.3,.6,(.6,.4,.4)),'badchan':('camp',.3,.16,.7),'moshe':('pool',.1,.02,.9,(.5,.6,.4)),'meara':('tunnel',.05,.02,.9,(.5,.65,.25)),'kamtza':('wall',.2,.12,.6,(.6,.5,.3)),'tselamim':('stones',.02,.35,.6,(.4,.5,.3)),'zaken':('roots',0,.1,.8,(.45,.4,.35)),'yareach':('moon',.05,.05,.95,(.62,.2,.2)),'reish':('fall',.05,.62,.9,(.5,.45,.35)),
'hindik':('fire2',0,.12,1),'otzar':('stream',.1,.55,.9,(.5,.4,.3)),'tevua':('field',0,.2,1,(.5,.5,.4)),'chinam':('road',0,.3,.72,(.75,.5,.3)),'maror':('cactus',.05,.35,.95,(.5,.5,.3)),'tzayad':('forest',0,.02,.62,(.6,.1,.4)),'kotzrim':('mt',0,.02,1,(.5,.35,.4)),'tit':('sea',.35,.12,.62,(.55,.3,.3)),'bitachon':('hor',0,.33,.6,(.85,.55,.3)),'bat-melech':('cliff2',0,.12,1,(.55,.4,.35)),'kaisar':('beach',0,.25,1,(.7,.4,.35)),'chiger':('tree',.15,.05,.6,(.35,.35,.35)),'shor-seh':('cow',0,.36,.8,(.4,.5,.3)),'avanim':('rocks',0,.55,.55,(.5,.5,.35)),'melech-anav':('cloud',0,.18,.85,(.65,.45,.35)),'zvuv':('book',0,.38,1,(.4,.6,.3)),'rav-ben':('camels',.1,.2,.75,(.5,.5,.35)),'chacham-tam':('valley',0,.35,.6,(.35,.4,.35)),'soharim':('sunsea',0,.28,1),'muchlafim':('horse',.05,.08,.85,(.45,.3,.3)),'baal-tefila':('night',.25,.1,.75,(.4,.3,.35)),'kabtzanim':('tree2',.08,0,.6,(.5,.4,.4)),
't-stories':('book',0,.3,1,(.62,.55,.35)),'t-family':('fire2',.05,.2,.95),'t-dream':('moon',.1,0,.9,(.6,.2,.2)),'t-shem':('roots',0,0,1,(.4,.4,.35)),'t-bohrim':('tree2',.17,0,.6,(.5,.55,.35)),'t-bracha':('down',0,.15,1,(.63,.45,.3)),'t-azkara':('moon',.2,0,.8,(.55,.22,.2)),'t-kohelet':('red',0,.36,1),'t-hatchala':('road',0,.25,.75,(.7,.45,.3)),'t-nachman':('forest',.2,.02,.6,(.6,.15,.4)),'t-odot':('convoy',.19,.1,.81,None),
'd-shinayim':('rocks',.4,.6,.5,(.5,.5,.3)),'d-nachash':('crack',0,.3,1,(.6,.3,.4)),'d-mayim':('sea2',.1,.3,.9,(.2,.3,.3)),'d-nefila':('cliff',0,.4,1,(.4,.5,.35)),'d-teufa':('cloud',.1,0,.9,(.8,.3,.35)),'d-chatuna':('fire',0,.12,1),'d-tinok':('dead',0,.05,.7,(.18,.4,.3)),'d-niftar':('night',.1,0,.9,(.3,.32,.3)),'d-redifa':('wadi',.3,.2,.6,(.5,.3,.4)),'d-kelev':('hor',0,.36,.55,(.85,.4,.3))}
def make():
    os.makedirs(OUT,exist_ok=True)
    for k,v in P.items():
        s,x,y,w=v[:4];g=v[4] if len(v)>4 else None;l=v[5] if len(v)>5 else 1.;m=cut(s,x,y,w);m=grade(cv2.GaussianBlur(m,(0,0),2.1) if s=='book' else m,g,l)            # דף עם שמות קדושים: רואים ספר, לא קוראים מילים
        cv2.imwrite(f'{OUT}/{k}.jpg',m,[cv2.IMWRITE_JPEG_QUALITY,80,cv2.IMWRITE_JPEG_PROGRESSIVE,1]);cv2.imwrite(f'{OUT}/{k}.s.jpg',cv2.resize(m,(300,169),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,78])
    # הלילה: 400 על 340. צילום לילה של נוף, ומדורה שנגזרה מצילום של מדורה, לפי האור שלה
    n=grade(cut('night',.12,0,.86,400/340,1200),None,1.0);cv2.imwrite(OUT+'/night.jpg',(n*.72).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,80,cv2.IMWRITE_JPEG_PROGRESSIVE,1])
    m=load('fire2');HH,WW=m.shape[:2];print('fire2',WW,HH);s=int(FIRE[2]*WW);x0=int(FIRE[0]*WW);y0=int(FIRE[1]*HH);c=cv2.resize(m[y0:y0+s,x0:x0+s],(480,480),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    y,x=np.mgrid[0:480,0:480]/480.;l=c.max(-1);a=np.clip((l-.30)/.42,0,1);r=np.clip(1.02-np.sqrt(((x-.46)/.47)**2+((y-.52)/.5)**2),0,1);r=np.clip(r*2.1,0,1)**1.25;a=(a*r)[...,None]
    cv2.imwrite(OUT+'/fire.webp',(np.concatenate([np.clip(c*1.08,0,1),a],-1)*255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,86])
    # השיירה: אותה תמונה פעמיים, חשוכה ומוארת. בסיום נדלק רכב לכל סיפור
    m=grade(cut('convoy',*P['t-odot'][1:4]),None,1.05);cv2.imwrite(OUT+'/shayara.jpg',m,[cv2.IMWRITE_JPEG_QUALITY,82])
if __name__=='__main__': make()
