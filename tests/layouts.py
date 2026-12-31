import sys
sys.path.insert(0,'src')
from layout import Screen,arrange,canvas,card_position
import json,itertools
config=json.load(open('config/default.json'))
cases=[(800,600),(1024,768),(1280,720),(1366,768),(1440,900),(1920,1080),(2560,1440),(3440,1440),(3840,2160),(5120,1440),(1080,1920),(2160,3840)]
scenarios=[[Screen('A',0,0,w,h)] for w,h in cases]
scenarios+=[[Screen('DP-2',0,0,1920,1080),Screen('DP-3',1920,0,1920,1080)],
            [Screen('left',0,0,1280,1024),Screen('right',1280,0,2560,1440,True)],
            [Screen('a',0,1080,1920,1080,True),Screen('b',0,0,1920,1080)],
            [Screen('l',0,0,1080,1920),Screen('r',1080,0,1920,1080,True)],
            [Screen('a',0,0,1920,1080),Screen('b',0,0,1920,1080)],
            [Screen('a',0,0,2560,1440),Screen('b',2560,360,1920,1080)]]
for monitors in scenarios:
    x,y,w,h=canvas(monitors)
    for factor in (65,100,120):
        config['Scala']=factor
        scale,boxes=arrange(monitors,config)
        if min(x+w//2-boxes[3][0]-boxes[3][2],boxes[4][0]-x-w//2)<=455*scale:
            boxes.append(card_position(boxes,scale))
        for l,t,a,b in boxes:
            assert x<=l and y<=t and l+a<=x+w and t+b<=y+h,(w,h,boxes)
        for p,q in itertools.combinations(boxes,2):
            l,t,a,b=p
            u,v,r,s=q
            assert l+a<=u or u+r<=l or t+b<=v or v+s<=t,(w,h,factor,p,q)
print(len(scenarios)*3,'layout OK')
