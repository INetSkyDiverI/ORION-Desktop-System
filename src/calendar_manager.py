import sys,datetime
from PIL import Image,ImageOps,ImageFilter
if not hasattr(Image,'Resampling'):Image.Resampling=Image                 # Pillow < 9.1 (Slackware 15)
sys.path.insert(0,'calendar')
import aggiorna

def compose(path,enabled,target,size=(3840,1080)):
    with Image.open(path) as source:
        original=source.convert('RGB')
    if size[0]/size[1]>=2.7:
        image=ImageOps.fit(original,size,Image.Resampling.LANCZOS)
    else:
        image=ImageOps.fit(original,size,Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(24))
        image=image.point(lambda x:int(x*.48))
        art=ImageOps.contain(original,size,Image.Resampling.LANCZOS)
        image.paste(art,((size[0]-art.width)//2,(size[1]-art.height)//2))
    if enabled:
        day=datetime.date.today()
        panel,_=aggiorna.deep_space_calendar(day,aggiorna.holiday(day),42)
        panel.thumbnail((int(size[0]*.4),int(size[1]*.28)))
        image.paste(panel,(size[0]-panel.width-40,size[1]-panel.height-60),panel)
    image.save(target,quality=96)
