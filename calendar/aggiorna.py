#!/usr/bin/env python3
"""Render del desktop panoramico, aggiornato localmente ogni giorno."""
import subprocess
from datetime import date, timedelta
from pathlib import Path
from functools import lru_cache
from math import sin, cos, sqrt, radians, dist, pi, floor, ceil
import argparse
import random
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
if not hasattr(Image,'Resampling'):Image.Resampling=Image                 # Pillow < 9.1 (Slackware 15)

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'originali'
TARGET = ROOT.parent / 'Grafica' / 'Star Trek - Sfondi panoramici'
# Coordinate rilevate sulle anteprime 960 × 270. Seguire la superficie vetrata
# e i profili dei pannelli davanti al vetro.
WINDOWS = {
 2: [[(191,61),(197,49),(216,40),(290,35),(605,32),(744,38),(760,48),(769,65),(770,126),(763,141),(748,147),(694,146),(680,155),(213,155),(198,149),(190,136)]],
 4: [[(177,54),(182,36),(199,23),(230,20),(731,20),(758,26),(774,38),(782,57),(783,100),(783,122),(781,135),(776,144),(770,151),(764,154),(735,154),(719,159),(708,165),(209,164),(188,157),(180,144),(176,126)]],
 6: [[(173,57),(178,38),(195,23),(220,19),(736,19),(760,24),(776,37),(786,56),(786,131),(780,148),(766,157),(670,157),(663,165),(207,165),(186,157),(175,144)]],
 8: [[(166,125),(185,73),(206,23),(221,20),(746,20),(764,40),(782,76),(793,126),(773,147),(709,148),(695,164),(515,164),(504,153),(451,153),(439,164),(204,165)]],
 10:[[(184,54),(190,38),(205,26),(230,23),(741,23),(763,31),(775,51),(779,121),(777,133),(773,143),(768,149),(762,151),(704,152),(693,156),(681,159),(211,159),(194,148),(186,129)]],
 11:[[(155,52),(161,34),(181,22),(215,19),(755,19),(778,23),(794,38),(804,61),(804,148),(755,148),(741,163),(178,163),(166,151),(157,137)]],
 12:[[(169,67),(177,55),(212,55),(217,33),(740,33),(745,53),(788,54),(790,136),(784,151),(666,151),(650,160),(188,160),(175,148),(169,135)]],
 15:[[(190,65),(198,42),(218,29),(248,25),(706,25),(739,30),(756,44),(766,65),(765,130),(755,143),(670,150),(654,160),(227,160),(208,153),(197,140)]],
 16:[[(27,135),(32,102),(46,73),(70,47),(108,26),(166,12),(235,7),(731,7),(793,14),(845,33),(888,66),(916,96),(925,108),(929,125),(929,139),(919,171),(893,204),(855,228),(802,243),(735,250),(212,250),(156,246),(109,233),(72,214),(43,187),(29,158)]],
 17:[[(62,107),(81,70),(109,36),(133,34),(286,42),(316,47),(328,54),(327,67),(287,137),(249,137),(245,124),(235,119),(218,121),(209,130),(208,153),(100,156),(83,149),(69,135)],[(309,136),(358,53),(372,43),(580,42),(596,47),(647,135),(627,151),(588,151),(572,137),(554,137),(536,151),(393,151),(375,143),(349,137)],[(634,51),(648,40),(676,35),(718,27),(759,18),(803,12),(835,8),(851,8),(865,14),(877,28),(894,49),(906,67),(911,74),(757,96),(737,110),(716,151),(698,151),(698,127),(685,122),(665,123),(654,133)]],
 18:[[(161,53),(172,34),(190,23),(216,21),(753,21),(778,26),(796,42),(804,62),(804,130),(799,147),(666,149),(650,162),(192,161),(174,151),(162,135)]],
 19:[[(177,57),(184,43),(204,32),(228,29),(751,29),(769,36),(780,51),(785,140),(706,143),(690,166),(205,168),(187,156),(177,141)]],
 20:[[(154,57),(161,39),(179,29),(205,27),(760,24),(784,32),(799,49),(805,73),(806,143),(704,145),(688,164),(181,165),(164,154),(155,137)]],
 21:[[(170,58),(175,42),(193,28),(218,22),(741,22),(765,31),(782,46),(789,67),(789,147),(675,149),(658,167),(195,168),(181,157),(171,140)]],
 22:[[(172,60),(178,43),(194,36),(219,35),(743,35),(768,42),(783,58),(791,80),(791,132),(789,146),(650,148),(638,151),(631,156),(624,171),(200,171),(185,166),(177,160),(172,149)]],
 23:[[(191,59),(197,44),(215,34),(238,29),(721,28),(745,35),(760,49),(768,68),(766,151),(679,152),(662,164),(220,164),(202,153),(192,137)]],
 24:[[(169,60),(176,46),(196,35),(220,31),(743,31),(765,37),(784,51),(794,70),(793,157),(673,163),(658,165),(196,164),(180,152),(169,139)]],
 25:[[(187,63),(196,42),(218,27),(242,23),(728,23),(750,29),(768,47),(777,70),(777,148),(749,150),(738,164),(218,164),(198,152),(187,136)]],
 26:[[(174,58),(180,43),(198,33),(222,29),(740,29),(764,37),(781,52),(786,73),(787,128),(779,154),(194,154),(182,142),(174,125)]],
 27:[[(171,54),(180,39),(200,27),(225,24),(740,24),(766,30),(782,48),(790,66),(790,148),(702,149),(689,163),(196,164),(181,152),(171,135)]],
}
# Quattro vertici dei monitor originali (alto-sinistra, alto-destra,
# basso-destra, basso-sinistra) per la proiezione prospettica dei contenuti.
SCREENS = {
    2: (((689,157),(831,160),(801,237),(650,228)),((842,163),(959,166),(946,245),(817,237))),
    4: (((713,164),(829,166),(799,239),(678,231)),((839,168),(950,171),(924,251),(809,241))),
    6: (((655,162),(814,164),(782,238),(624,229)),((829,165),(955,166),(936,244),(794,237))),
    8: (((712,155),(819,156),(787,213),(683,208)),((841,159),(958,161),(928,233),(802,225))),
    10: (((683,159),(834,159),(802,236),(648,226)),((848,162),(959,165),(934,247),(813,239))),
    11: (((758,155),(958,158),(931,228),(727,210)),((730,220),(918,239),(899,270),(706,257))),
    12: (((656,158),(826,161),(796,233),(623,225)),((838,163),(959,169),(936,243),(810,234))),
    15: (((668,159),(827,160),(797,233),(628,222)),((840,160),(959,162),(936,244),(808,235))),
    18: (((655,156),(826,159),(794,224),(622,216)),((838,160),(958,165),(936,241),(808,230))),
    19: (((697,153),(824,154),(802,236),(666,230)),((836,153),(958,153),(943,242),(820,237))),
    20: (((693,153),(836,154),(810,230),(663,221)),((846,154),(955,157),(936,236),(819,230))),
    21: (((656,157),(810,159),(779,234),(619,224)),((831,161),(959,165),(936,242),(793,234))),
    22: (((635,153),(794,155),(758,230),(610,218)),((807,153),(958,153),(934,243),(776,232))),
    23: (((687,158),(814,160),(789,232),(650,225)),((827,161),(958,164),(938,243),(800,234))),
    24: (((673,169),(807,165),(775,232),(643,224)),((831,157),(959,153),(944,243),(797,239))),
    25: (((738,157),(856,159),(829,245),(705,238)),((856,159),(959,164),(951,252),(829,245))),
    26: (((791,191),(959,200),(944,267),(746,245)),((839,131),(959,133),(954,189),(797,181))),
    27: (((697,159),(838,157),(813,225),(667,217)),((849,160),(958,164),(937,234),(823,224))),
}
# Zone utili all'interno delle grafiche originali, in coordinate del
# display raddrizzato (470 × 190). Le barre LCARS e la cornice restano visibili.
SCREEN_CONTENT = {
    2: (((48,27),(465,27),(469,167),(64,154)),((89,26),(468,28),(469,165),(101,157))),
    4: (((111,30),(462,33),(463,165),(111,160)),((84,30),(458,34),(459,163),(96,157))),
    6: (((69,32),(468,28),(469,158),(73,156)),((112,29),(468,29),(469,161),(118,154))),
    8: (((62,26),(447,31),(454,167),(68,154)),((73,28),(467,31),(469,145),(90,139))),
    10: (((57,30),(467,36),(469,163),(71,152)),((91,29),(469,34),(469,161),(101,155))),
    11: (((19,19),(453,20),(455,171),(24,166)),((65,12),(353,18),(350,175),(70,171))),
    12: (((51,27),(452,25),(452,165),(59,155)),((75,27),(466,27),(466,166),(84,157))),
    15: (((65,26),(467,28),(465,151),(86,153)),((123,34),(468,34),(469,153),(127,151))),
    18: (((43,26),(460,28),(460,160),(42,156)),((38,40),(452,38),(452,151),(35,150))),
    19: (((105,33),(467,30),(469,160),(125,152)),((90,41),(465,35),(465,158),(101,153))),
    20: (((78,32),(467,32),(469,161),(75,158)),((77,37),(466,35),(467,157),(84,154))),
    21: (((91,28),(467,30),(469,162),(90,157)),((86,29),(467,25),(469,159),(97,155))),
    22: (((47,32),(467,30),(469,164),(47,157)),((113,38),(469,35),(469,162),(112,153))),
    23: (((73,35),(466,34),(469,164),(79,155)),((76,33),(469,32),(469,159),(88,154))),
    24: (((51,24),(469,31),(469,167),(57,158)),((113,48),(467,47),(469,164),(118,156))),
    25: (((79,35),(467,34),(469,165),(89,158)),((105,47),(469,44),(469,164),(111,159))),
    26: (((24,22),(426,29),(431,162),(45,153)),((70,39),(410,39),(407,168),(99,158))),
    27: (((81,30),(478,30),(478,151),(81,153)),((81,29),(467,28),(465,147),(80,149))),
}

# Ingombro della C sul vetro raddrizzato: quattro punti misurati sui
# bordi delle barre originali, prima di riapplicare la prospettiva.
LCARS_FRAME = {
    2: (((8,9),(450,9),(465,183),(24,169)),((34,7),(452,7),(458,182),(45,175))),
    4: (((62,11),(447,12),(462,183),(62,178)),((27,13),(437,14),(448,183),(43,178))),
    6: (((34,20),(446,13),(469,172),(38,171)),((52,13),(455,13),(469,179),(65,174))),
    8: (((20,3),(410,4),(440,189),(30,176)),((26,4),(454,5),(463,165),(46,156))),
    10: (((24,15),(460,17),(465,180),(37,169)),((41,15),(456,15),(457,181),(46,172))),
    12: (((19,17),(449,4),(455,183),(33,174)),((23,12),(431,10),(442,180),(30,178))),
    15: (((33,18),(455,18),(455,166),(52,164)),((72,19),(454,19),(457,161),(77,158))),
    19: (((54,14),(466,14),(469,180),(64,175)),((31,22),(449,22),(461,172),(26,170))),
    20: (((49,20),(462,17),(469,176),(47,178)),((29,19),(445,14),(451,180),(41,176))),
    21: (((39,12),(458,12),(469,175),(41,175)),((28,10),(451,9),(469,177),(43,175))),
    22: (((22,19),(462,16),(461,182),(17,173)),((67,20),(462,20),(459,179),(61,177))),
    23: (((22,14),(455,15),(462,179),(36,172)),((13,14),(449,14),(457,182),(21,178))),
    24: (((27,4),(464,5),(469,185),(40,179)),((47,21),(463,22),(465,185),(50,177))),
    25: (((18,19),(446,19),(469,183),(31,180)),((32,29),(461,25),(447,183),(45,180))),
    26: (None,((22,17),(391,16),(387,187),(61,183))),
    27: (((42,9),(469,10),(469,166),(44,166)),((33,9),(457,5),(447,163),(33,165))),
}

PLANETS = ['Mercurio','Venere','Terra','Marte','Giove','Saturno','Urano','Nettuno']
# NASA/JPL: https://ssd.jpl.nasa.gov/planets/approx_pos.html (1800–2050).
# a, e, I, L, longitudine del perielio, longitudine del nodo; tassi per secolo.
ELEMENTS = [
 ((.38709927,.20563593,7.00497902,252.25032350,77.45779628,48.33076593),(.00000037,.00001906,-.00594749,149472.67411175,.16047689,-.12534081)),
 ((.72333566,.00677672,3.39467605,181.97909950,131.60246718,76.67984255),(.00000390,-.00004107,-.00078890,58517.81538729,.00268329,-.27769418)),
 ((1.00000261,.01671123,-.00001531,100.46457166,102.93768193,0),(.00000562,-.00004392,-.01294668,35999.37244981,.32327364,0)),
 ((1.52371034,.09339410,1.84969142,-4.55343205,-23.94362959,49.55953891),(.00001847,.00007882,-.00813131,19140.30268499,.44441088,-.29257343)),
 ((5.20288700,.04838624,1.30439695,34.39644051,14.72847983,100.47390909),(-.00011607,-.00013253,-.00183714,3034.74612775,.21252668,.20469106)),
 ((9.53667594,.05386179,2.48599187,49.95424423,92.59887831,113.66242448),(-.00125060,-.00050991,.00193609,1222.49362201,-.41897216,-.28867794)),
 ((19.18916464,.04725744,.77263783,313.23810451,170.95427630,74.01692503),(-.00196176,-.00004397,-.00242939,428.48202785,.40805281,.04240589)),
 ((30.06992276,.00859048,1.77004347,-55.12002969,44.96476227,131.78422574),(.00026291,.00005105,.00035372,218.45945325,-.32241464,-.00508664)),
]

def position(index, day):
    t = ((day-date(2000,1,1)).days) / 36525
    base, rates = ELEMENTS[index]
    a,e,i,l,p,n = [v+r*t for v,r in zip(base,rates)]
    i,l,p,n = map(radians,(i,l,p,n))
    m = (l-p+pi)%(2*pi)-pi
    E = m
    for _ in range(12):
        E -= (E-e*sin(E)-m)/(1-e*cos(E))
    x,y = a*(cos(E)-e),a*sqrt(1-e*e)*sin(E)
    w = p-n
    return ((cos(w)*cos(n)-sin(w)*sin(n)*cos(i))*x+(-sin(w)*cos(n)-cos(w)*sin(n)*cos(i))*y,
            (cos(w)*sin(n)+sin(w)*cos(n)*cos(i))*x+(-sin(w)*sin(n)+cos(w)*cos(n)*cos(i))*y,
            sin(w)*sin(i)*x+cos(w)*sin(i)*y)

def distance_km(index, day):
    return dist(position(2,day),position(index,day))*149597870.7

def holiday(day):
    y=day.year
    a=y%19; b,c=divmod(y,100); d,e=divmod(b,4); f=(b+8)//25; g=(b-f+1)//3
    h=(19*a+b-d-g+15)%30; i,k=divmod(c,4); l=(32+2*e+2*i-h-k)%7
    m=(a+11*h+22*l)//451; month, rest=divmod(h+l-7*m+114,31)
    easter=date(y,month,rest+1)
    fixed={(1,1):'BUON ANNO', (1,6):'BUONA EPIFANIA', (2,14):'SAN VALENTINO', (4,25):'FESTA DELLA LIBERAZIONE', (5,1):'FESTA DEI LAVORATORI', (6,2):'FESTA DELLA REPUBBLICA', (8,15):'BUON FERRAGOSTO', (10,31):'HALLOWEEN', (11,1):'OGNISSANTI', (12,8):'IMMACOLATA', (12,24):'VIGILIA DI NATALE', (12,25):'BUON NATALE', (12,26):'SANTO STEFANO', (12,31):'SAN SILVESTRO'}
    if day==easter: return 'BUONA PASQUA'
    if day==easter+timedelta(days=1): return 'BUONA PASQUETTA'
    if (day.month,day.day) in fixed: return fixed[day.month,day.day]
    if day.month==12 and 15<=day.day<=23: return 'BUONE FESTE · NATALE IN ARRIVO'
    return ''

def font_path(name):
    """Cerca il font ovunque: Debian, Arch e Slackware usano cartelle diverse."""
    for root,_,files in os.walk('/usr/share/fonts'):
        if name in files:return os.path.join(root,name)
    return subprocess.check_output(['fc-match','-f','%{file}',name.split('-')[0].split('.')[0]],text=True)

FONT=font_path('NotoSansDisplay-CondensedMedium.ttf')
BOLD=font_path('NotoSansDisplay-SemiCondensedBold.ttf')
DAYS=['LUNEDÌ','MARTEDÌ','MERCOLEDÌ','GIOVEDÌ','VENERDÌ','SABATO','DOMENICA']
MONTHS=['GENNAIO','FEBBRAIO','MARZO','APRILE','MAGGIO','GIUGNO','LUGLIO','AGOSTO','SETTEMBRE','OTTOBRE','NOVEMBRE','DICEMBRE']
AMBER=(255,175,95,255)
LILAC=(184,162,243,255)
BLUE=(125,213,247,255)
ICE=(212,239,250,255)


def font(size,bold=False):
    return ImageFont.truetype(BOLD if bold else FONT,size)


def fit_text(draw,xy,text,size,max_width,fill,bold=False,anchor=None):
    while size>12 and draw.textlength(text,font=font(size,bold))>max_width:
        size-=1
    draw.text(xy,text,font=font(size,bold),fill=fill,anchor=anchor)


# Immagini festive generate come tavole di miniature isolate, in modo che
# la decorazione si integri nella luce e nel colore del terminale.
@lru_cache(maxsize=12)
def festive_asset(label):
    if 'VIGILIA DI NATALE' in label:
        filename,columns,rows,index='festivita-speciali.png',2,2,3
    elif 'OGNISSANTI' in label:
        filename,columns,rows,index='festivita-speciali.png',2,2,0
    elif 'IMMACOLATA' in label:
        filename,columns,rows,index='festivita-speciali.png',2,2,1
    elif 'LAVORATORI' in label:
        filename,columns,rows,index='festivita-speciali.png',2,2,2
    else:
        filename,columns,rows='festivita.png',4,2
        if 'NATAL' in label or 'FESTE' in label or 'STEFANO' in label: index=0
        elif 'PASQU' in label: index=1
        elif 'VALENTINO' in label: index=4
        elif 'HALLOWEEN' in label: index=3
        elif 'LIBERAZIONE' in label or 'REPUBBLICA' in label: index=5
        elif 'EPIFANIA' in label: index=6
        elif 'FERRAGOSTO' in label: index=7
        else: index=2
    with Image.open(ROOT/filename) as img:
        w,h=img.size; col,row=index%columns,index//columns
        sprite=img.crop((w*col//columns,h*row//rows,w*(col+1)//columns,h*(row+1)//rows)).convert('RGB')
    red,green,blue=sprite.split()
    brightness=ImageChops.lighter(ImageChops.lighter(red,green),blue)
    box=brightness.point(lambda p:255 if p>25 else 0).getbbox()
    if box:
        sprite=sprite.crop(box);brightness=brightness.crop(box)
    sprite.putalpha(brightness.point(lambda p:min(255,max(0,(p-5)*10))))
    return sprite


def place_festive_art(panel,label,area):
    if not label: return
    left,top,right,bottom=area
    art=festive_asset(label).copy()
    art.thumbnail((right-left,bottom-top),Image.Resampling.LANCZOS)
    panel.alpha_composite(art,(left+(right-left-art.width)//2,top+(bottom-top-art.height)//2))


def planet_thumbnail(screen,asset,area,accent):
    left,top,right,bottom=area
    d=ImageDraw.Draw(screen)
    d.ellipse((left+6,top+3,right-6,bottom-3),outline=(*accent[:3],110),width=2)
    d.arc((left,top+15,right,bottom-10),15,155,fill=accent,width=3)
    d.arc((left,top+15,right,bottom-10),198,335,fill=accent,width=3)
    planet=asset.copy().convert('RGB'); planet.thumbnail((right-left-30,bottom-top-15),Image.Resampling.LANCZOS)
    alpha=planet.convert('L').point(lambda p:min(255,p*12))
    planet.putalpha(alpha)
    screen.alpha_composite(planet,(left+(right-left-planet.width)//2,top+(bottom-top-planet.height)//2))

def terminal_palette(number,calendar=False):
    if number in (11,12,17,18) or (number==22 and not calendar):
        return (70,190,245,255),(39,112,192,255),(179,232,248,255),(2,11,22,255)
    if number==6:
        return (236,190,102,255),(174,151,234,255),(231,222,250,255),(6,9,18,255)
    return (255,187,94,255),(202,145,226,255),(239,226,248,255),(13,9,17,255)


def screen_ratio(quad):
    # L'altezza perpendicolare alla base tiene conto dell'inclinazione del
    # monitor, evitando di schiacciare o allungare i caratteri quando proiettati.
    a,b,c,d=quad
    width=(dist(a,b)+dist(c,d))/2
    area=abs(sum(x*v-u*y for (x,y),(u,v) in zip(quad,quad[1:]+quad[:1])))/2
    return width*width/area


def porthole_terminal(index,day,number,label,ratio):
    # Display sulla zona della scritta Debian del telaio metallico: il
    # perimetro più ampio copre integralmente la vecchia targhetta.
    height=420; width=round(height*ratio)
    screen=Image.new('RGBA',(width,height),terminal_palette(number)[3]);d=ImageDraw.Draw(screen)
    primary,secondary,ink,dark=terminal_palette(number)
    d.rounded_rectangle((5,5,width-6,height-6),radius=22,outline=primary,width=5)
    d.rounded_rectangle((19,19,width-20,57),radius=15,fill=primary)
    fit_text(d,(36,28),'REGISTRO DI BORDO',26,width-230,dark,True,anchor='lt')
    d.text((width-151,28),'DEBIAN 12',font=font(25,True),fill=dark,anchor='lt')
    art_left=width-232 if label else width-25
    fit_text(d,(34,78),PLANETS[index].upper(),72,art_left-54,primary,True,anchor='lt')
    km=distance_km(index,day); value=f'{round(km/1000)*1000:,}'.replace(',','.')
    fit_text(d,(34,166),f'{value} km DALLA TERRA',57,art_left-54,ink,True,anchor='lt')
    fit_text(d,(34,243),f'{day:%d/%m/%Y}  •  {DAYS[day.weekday()]}',47,art_left-54,ink,True,anchor='lt')
    if label:
        place_festive_art(screen,label,(art_left+8,78,width-20,310))
        fit_text(d,(34,326),holiday_message(day,label),55,width-66,primary,True,anchor='lt')
    else:
        fit_text(d,(34,326),f'SETTIMANA {day.isocalendar().week:02d}',49,width-66,primary,True,anchor='lt')
    return screen


def holiday_message(day,label):
    if 'NATALE IN ARRIVO' in label:
        days=(date(day.year,12,25)-day).days
        return f'NATALE TRA {days} GIORNI' if days!=1 else 'NATALE DOMANI'
    return label


def perspective_coefficients(target,source):
    equations=[]; values=[]
    for (x,y),(u,v) in zip(target,source):
        equations.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]])
        values.extend([u,v])
    matrix=[list(map(float,row))+[float(value)] for row,value in zip(equations,values)]
    for i in range(8):
        pivot=max(range(i,8),key=lambda j: abs(matrix[j][i]))
        matrix[i],matrix[pivot]=matrix[pivot],matrix[i]
        scale=matrix[i][i]
        matrix[i]=[value/scale for value in matrix[i]]
        for j in range(8):
            if i!=j:
                factor=matrix[j][i]
                matrix[j]=[value-factor*anchor for value,anchor in zip(matrix[j],matrix[i])]
    return [row[-1] for row in matrix]


def content_quad(quad,region):
    transform=perspective_coefficients(
        [(0,0),(470,0),(470,190),(0,190)],quad)
    a,b,c,d,e,f,g,h=transform
    return tuple(((a*x+b*y+c)/(g*x+h*y+1),
                  (d*x+e*y+f)/(g*x+h*y+1)) for x,y in region)


def screen_background(image,quad):
    # Campiona il fondo scuro del display originale, ignorando scritte e luci.
    transform=perspective_coefficients([(0,0),(94,0),(94,38),(0,38)],
                                      [(x*4,y*4) for x,y in quad])
    sample=image.transform((94,38),Image.Transform.PERSPECTIVE,transform,
                           Image.Resampling.BILINEAR)
    pixels=sorted(sample.getdata(),key=lambda rgb:sum(rgb))
    dark=pixels[len(pixels)//5:len(pixels)*2//5]
    return tuple(round(sum(pixel[channel] for pixel in dark)/len(dark))
                 for channel in range(3))+(255,)


def native_frame_mask(image,quad,number,calendar):
    """Isola le barre della C dal testo originale nel display raddrizzato."""
    if number in (11,18) or (number==26 and not calendar):
        return None
    width,height=470,190
    transform=perspective_coefficients([(0,0),(width,0),(width,height),(0,height)],
                                      [(x*4,y*4) for x,y in quad])
    rectified=image.transform((width,height),Image.Transform.PERSPECTIVE,transform,
                              Image.Resampling.BICUBIC)
    active=bytearray(max(rgb)>100 and max(rgb)-min(rgb)>35
                     for rgb in rectified.getdata())
    protected=bytearray(width*height)
    for start in range(width*height):
        if not active[start]:
            continue
        active[start]=0
        stack=[start]; points=[]
        while stack:
            pixel=stack.pop()
            points.append(pixel)
            x,y=pixel%width,pixel//width
            for nx,ny in ((x-1,y),(x+1,y),(x,y-1),(x,y+1),
                          (x-1,y-1),(x+1,y-1),(x-1,y+1),(x+1,y+1)):
                if 0<=nx<width and 0<=ny<height and active[ny*width+nx]:
                    neighbor=ny*width+nx
                    active[neighbor]=0
                    stack.append(neighbor)
        if len(points)<120:
            continue
        x0=min(z%width for z in points); x1=max(z%width for z in points)
        y0=min(z//width for z in points); y1=max(z//width for z in points)
        span_x=x1-x0; span_y=y1-y0
        top_bar=span_x>100 and y0<30 and y1>=8 and (y1<48 or (x0<75 and y1<85))
        bottom_bar=span_x>100 and y0>=140 and y1>=151
        left_bar=x0<75 and x1<180 and span_y>7 and y0>=5 and y1<=185
        if top_bar or bottom_bar or left_bar:
            for pixel in points:
                protected[pixel]=255
    mask=Image.frombytes('L',(width,height),bytes(protected))
    # Il bordo antialias e un sottile margine scuro mantengono la C originale
    # integra anche se la superficie utile le passa molto vicino.
    return mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.35))


def project_frame_mask(mask,quad,bounds):
    left,top,right,bottom=bounds
    target=[(x*4-left,y*4-top) for x,y in quad]
    source=[(0,0),(mask.width,0),(mask.width,mask.height),(0,mask.height)]
    transform=perspective_coefficients(target,source)
    return mask.transform((right-left,bottom-top),Image.Transform.PERSPECTIVE,
                          transform,Image.Resampling.BICUBIC)


def lcars_colors(image,quad,number,calendar):
    transform=perspective_coefficients([(0,0),(240,0),(240,100),(0,100)],
                                      [(x*4,y*4) for x,y in quad])
    sample=image.transform((240,100),Image.Transform.PERSPECTIVE,transform,
                           Image.Resampling.BICUBIC)
    primary,secondary,_,_=terminal_palette(number,calendar)
    def color(box,fallback):
        pixels=[rgb for rgb in sample.crop(box).getdata()
                if max(rgb)>90 and max(rgb)-min(rgb)>35]
        if not pixels:
            return fallback
        return tuple(sorted(rgb[i] for rgb in pixels)[len(pixels)//2]
                     for i in range(3))+(255,)
    return (color((0,0,38,27),primary),
            color((65,0,125,15),secondary),color((160,0,225,15),secondary),
            color((0,36,32,64),secondary),
            color((65,87,125,100),secondary),color((160,87,225,100),secondary))


def lcars_panel(image,quad,number,calendar,dark,index,day,label,asset):
    height=500; width=round(height*screen_ratio(quad))
    panel=Image.new('RGBA',(width,height),dark)
    elbow,top_left,top_right,middle,bottom_left,bottom_right=lcars_colors(image,quad,number,calendar)
    slim=number in (12,15) and not calendar
    stem=min(round(width*(.09 if slim else .135)),round(height*(.13 if slim else .18)))
    bar=round(height*(.067 if slim else .095))
    radius=round(height*(.15 if slim else .19))
    split=max(stem+radius//2,round(width*.22))
    gap=max(4,round(height*.009))
    # Una sola sagoma con archi concentrici crea raccordi continui.
    shape=Image.new('L',panel.size)
    sd=ImageDraw.Draw(shape)
    sd.rounded_rectangle((0,0,stem+radius*2,height-1),radius=radius,fill=255)
    sd.rounded_rectangle((radius,0,width-1,bar-1),radius=bar//2,fill=255)
    sd.rounded_rectangle((radius,height-bar,width-1,height-1),radius=bar//2,fill=255)
    sd.rounded_rectangle((stem,bar,width+radius,height-bar-1),
                         radius=max(8,radius//3),fill=0)
    colors=Image.new('RGBA',panel.size,elbow); d=ImageDraw.Draw(colors)
    for x in range(split,width):
        t=(x-split)/max(1,width-split-1)
        top=tuple(round(a+(b-a)*t) for a,b in zip(top_left,top_right))
        bottom=tuple(round(a+(b-a)*t) for a,b in zip(bottom_left,bottom_right))
        d.line((x,0,x,height//2),fill=top)
        d.line((x,height//2,x,height-1),fill=bottom)
    d.rectangle((0,round(height*.31),stem,round(height*.69)),fill=middle)
    for y in (round(height*.31),round(height*.69)):
        sd.rectangle((0,y-gap//2,stem,y+gap//2),fill=0)
    sd.rectangle((split-gap//2,0,split+gap//2,bar),fill=0)
    sd.rectangle((split-gap//2,height-bar,split+gap//2,height),fill=0)
    colors.putalpha(shape)
    panel.alpha_composite(colors)
    # Margine interno uniforme, indipendente dallo spessore della C.
    x=stem+round(height*.035); y=bar+round(height*.022)
    right=width-round(height*.035); lower=height-bar-round(height*.022)
    content_width=right-x; content_height=lower-y
    ratio=content_width/content_height
    if calendar:
        content=native_calendar(day,label,number,ratio,dark)
    else:
        content=native_navigation(index,day,number,asset,ratio,dark)
    panel.alpha_composite(content.resize((content_width,content_height),Image.Resampling.LANCZOS),(x,y))
    return panel


def clear_lcars(image,quad,region,mask,dark):
    if mask is None:
        return
    # Limita la pulizia alla superficie delle barre: i riflessi sul telaio
    # metallico esterno non fanno parte della cornice LCARS.
    cx=sum(x for x,y in region)/4; cy=sum(y for x,y in region)/4
    expanded=[(x+(-5 if x<cx else 5),y+(-5 if y<cy else 5)) for x,y in region]
    allowed=Image.new('L',mask.size)
    ImageDraw.Draw(allowed).polygon(expanded,fill=255)
    mask=ImageChops.multiply(mask,allowed)
    bounds=(floor(min(x for x,y in quad)*4),floor(min(y for x,y in quad)*4),
            ceil(max(x for x,y in quad)*4),ceil(max(y for x,y in quad)*4))
    protected=project_frame_mask(mask,quad,bounds)
    image.paste(dark[:3],bounds,protected)


def native_navigation(index,day,number,asset,ratio,dark):
    height=400; width=round(height*ratio)
    panel=Image.new('RGBA',(width,height),dark); d=ImageDraw.Draw(panel)
    primary,secondary,ink,_=terminal_palette(number)
    left=round(width*.045); right=width-left
    if number==17 or ratio<1.5:
        fit_text(d,(left,9),'NAVIGAZIONE / SISTEMA SOLARE',26,right-left,secondary,True,anchor='lt')
        fit_text(d,(left,49),PLANETS[index].upper(),83,right-left,primary,True,anchor='lt')
        fit_text(d,(left,138),'DISTANZA DALLA TERRA',30,right-left,ink,True,anchor='lt')
        km=distance_km(index,day)
        value=f'{round(km/1000)*1000:,}'.replace(',','.')
        fit_text(d,(left,177),f'{value} km',61,right-left,ink,True,anchor='lt')
        fit_text(d,(left,249),f'{km/149597870.7:.3f} UA • STIMA JPL'.replace('.',','),27,right-left,primary,True,anchor='lt')
        art_width=min(round(width*.65),210)
        center=width//2
        planet_thumbnail(panel,asset,(center-art_width//2,283,center+art_width//2,393),primary)
        return panel
    art_left=round(width*.67)
    text_right=art_left-round(width*.025)
    fit_text(d,(left,25),'NAVIGAZIONE  /  SISTEMA SOLARE',29,right-left,secondary,True,anchor='lt')
    fit_text(d,(left,61),PLANETS[index].upper(),109,text_right-left,primary,True,anchor='lt')
    d.line((left,181,text_right,181),fill=(*secondary[:3],180),width=2)
    fit_text(d,(left,202),'DISTANZA DALLA TERRA',35,text_right-left,ink,True,anchor='lt')
    km=distance_km(index,day)
    value=f'{round(km/1000)*1000:,}'.replace(',','.')
    fit_text(d,(left,246),f'{value} km',92,text_right-left,ink,True,anchor='lt')
    fit_text(d,(left,350),f'{km/149597870.7:.3f} UA   •   STIMA JPL'.replace('.',','),32,text_right-left,primary,True,anchor='lt')
    planet_thumbnail(panel,asset,(art_left,62,right,337),primary)
    return panel


def native_calendar_strip(day,label,number,ratio,dark):
    height=240; width=round(height*ratio)
    panel=Image.new('RGBA',(width,height),dark); d=ImageDraw.Draw(panel)
    primary,secondary,ink,_=terminal_palette(number,True)
    left=24; right=width-24
    divider=round(width*.52)
    art_left=round(width*.82) if label else right
    since=day.timetuple().tm_yday
    total=(date(day.year+1,1,1)-date(day.year,1,1)).days
    fit_text(d,(left,8),'CALENDARIO TERRESTRE',27,divider-left-12,secondary,True,anchor='lt')
    fit_text(d,(left,46),f'{day.day:02d} {MONTHS[day.month-1]} {day.year}',69,divider-left-12,primary,True,anchor='lt')
    fit_text(d,(left,132),DAYS[day.weekday()],43,divider-left-12,ink,True,anchor='lt')
    fit_text(d,(left,189),f'SETT. {day.isocalendar().week:02d} • GIORNO {since}/{total}',31,divider-left-12,ink,True,anchor='lt')
    d.line((divider,15,divider,220),fill=secondary,width=2)
    message=holiday_message(day,label) if label else f'{total-since} GIORNI ALLA FINE DELL’ANNO'
    words=message.split()
    split=min(range(1,len(words)),key=lambda i:abs(d.textlength(' '.join(words[:i]),font=font(51,True))-d.textlength(' '.join(words[i:]),font=font(51,True)))) if len(words)>1 else 0
    lines=[' '.join(words[:split]),' '.join(words[split:])] if split else [message]
    for row,line in enumerate(lines):
        fit_text(d,(divider+18,57+row*71),line,56,art_left-divider-28,primary,True,anchor='lt')
    if label:
        place_festive_art(panel,label,(art_left,20,right,height-18))
    return panel


def native_calendar(day,label,number,ratio,dark):
    if number==11 or ratio>3.6:
        return native_calendar_strip(day,label,number,ratio,dark)
    height=400; width=round(height*ratio)
    panel=Image.new('RGBA',(width,height),dark); d=ImageDraw.Draw(panel)
    primary,secondary,ink,_=terminal_palette(number,True)
    left=round(width*.045); right=width-left
    art_left=round(width*.70) if label else right
    date_right=art_left-round(width*.025)
    since=day.timetuple().tm_yday
    total=(date(day.year+1,1,1)-date(day.year,1,1)).days
    fit_text(d,(left,25),'CALENDARIO TERRESTRE',29,date_right-left,secondary,True,anchor='lt')
    if ratio>=2.6:
        fit_text(d,(left,61),f'{day.day:02d} {MONTHS[day.month-1]} {day.year}',85,date_right-left,primary,True,anchor='lt')
        fit_text(d,(left,155),DAYS[day.weekday()],47,date_right-left,ink,True,anchor='lt')
    else:
        fit_text(d,(left,56),f'{day.day:02d}',117,round((date_right-left)*.38),primary,True,anchor='lt')
        month_left=left+round((date_right-left)*.43)
        fit_text(d,(month_left,70),MONTHS[day.month-1],52,date_right-month_left,ink,True,anchor='lt')
        fit_text(d,(month_left,127),str(day.year),52,date_right-month_left,primary,True,anchor='lt')
        fit_text(d,(left,185),DAYS[day.weekday()],46,date_right-left,ink,True,anchor='lt')
    fit_text(d,(left,243),f'SETT. {day.isocalendar().week:02d}  •  GIORNO {since}/{total}',37,date_right-left,ink,True,anchor='lt')
    d.line((left,290,date_right,290),fill=secondary,width=3)
    d.line((left,290,left+round((date_right-left)*since/total),290),fill=primary,width=5)
    if label:
        place_festive_art(panel,label,(art_left,49,right,285))
        fit_text(d,(left,316),holiday_message(day,label),65,right-left,primary,True,anchor='lt')
    else:
        fit_text(d,(left,316),f'{total-since} GIORNI ALLA FINE DELL’ANNO',47,right-left,primary,True,anchor='lt')
    return panel


def project_screen(image,screen,quad,*,native=False,frame=None):
    # I tratti semitrasparenti vengono fusi con il nero del monitor,
    # evitando che il contenuto originale riaffiori sotto barre e cornici.
    background=Image.new('RGBA',screen.size,(*screen.getpixel((0,0))[:3],255))
    background.alpha_composite(screen)
    screen=background
    corners=Image.new('L',screen.size)
    ImageDraw.Draw(corners).rounded_rectangle((0,0,screen.width-1,screen.height-1),radius=round(screen.height*(.012 if native else .035)),fill=255)
    screen.putalpha(corners)
    # Mappa omografica inversa: ciascuno dei quattro angoli del contenuto
    # coincide con il rispettivo angolo della superficie del monitor.
    target=[(x*4,y*4) for x,y in quad]
    left,top=floor(min(x for x,y in target)),floor(min(y for x,y in target))
    right,bottom=ceil(max(x for x,y in target)),ceil(max(y for x,y in target))
    target=[(x-left,y-top) for x,y in target]
    source=[(0,0),(screen.width-1,0),(screen.width-1,screen.height-1),(0,screen.height-1)]
    transform=perspective_coefficients(target,source)
    projected=screen.transform((right-left,bottom-top),Image.Transform.PERSPECTIVE,transform,Image.Resampling.BICUBIC)
    # Il contorno rimane parte del monitor originale, con bordo antialias.
    alpha=projected.getchannel('A').filter(ImageFilter.GaussianBlur(2.0 if native else 1.0))
    if frame is not None:
        frame_mask,frame_quad=frame
        protected=project_frame_mask(frame_mask,frame_quad,(left,top,right,bottom))
        alpha=ImageChops.multiply(alpha,ImageChops.invert(protected))
    projected.putalpha(alpha)
    image.paste(projected,(left,top),projected)


def apply_terminals(image,number,index,day,label,asset):
    if number in SCREENS:
        frames=LCARS_FRAME.get(number,(None,None))
        for calendar,(quad,region,frame_region) in enumerate(
                zip(SCREENS[number],SCREEN_CONTENT[number],frames)):
            content=content_quad(quad,region)
            dark=screen_background(image,content)
            mask=native_frame_mask(image,quad,number,bool(calendar))
            if frame_region is not None:
                frame_quad=content_quad(quad,frame_region)
                panel=lcars_panel(image,frame_quad,number,bool(calendar),dark,index,day,label,asset)
                clear_lcars(image,quad,frame_region,mask,dark)
                # Copre anche i vecchi simboli che uscivano dalla zona della C.
                blank=Image.new('RGBA',(470,190),dark)
                project_screen(image,blank,content,native=True)
                if number==12 and not calendar:
                    tail=content_quad(quad,((60,1),(455,1),(455,30),(60,30)))
                    project_screen(image,blank,tail,native=True)
                if number==15 and not calendar:
                    tail=content_quad(quad,((350,142),(469,142),(469,181),(350,181)))
                    project_screen(image,blank,tail,native=True)
                if number==21 and calendar:
                    tail=content_quad(quad,((449,153),(476,156),(476,184),(449,184)))
                    project_screen(image,blank,tail,native=True)
                if number==27 and not calendar:
                    for region in (((447,5),(480,5),(480,35),(447,35)),
                                   ((447,144),(480,144),(480,170),(447,170))):
                        project_screen(image,blank,content_quad(quad,region),native=True)
                project_screen(image,panel,frame_quad,native=True)
            else:
                ratio=screen_ratio(content)
                if calendar:
                    panel=native_calendar(day,label,number,ratio,dark)
                else:
                    panel=native_navigation(index,day,number,asset,ratio,dark)
                project_screen(image,panel,content,native=True,
                               frame=(mask,quad) if mask is not None else None)
    elif number==17:
        quad=((740,115),(959,94),(934,230),(709,213))
        nav=content_quad(quad,((25,25),(222,18),(222,169),(25,169)))
        calendar=content_quad(quad,((222,18),(453,13),(453,169),(222,169)))
        # Un unico vetro originale con due colonne di informazioni.
        dark=screen_background(image,content_quad(quad,((25,25),(453,13),(453,166),(25,167))))
        project_screen(image,native_navigation(index,day,number,asset,screen_ratio(nav),dark),nav,native=True)
        project_screen(image,native_calendar(day,label,number,screen_ratio(calendar),dark),calendar,native=True)
    elif number==16:
        quad=((861,216),(955,216),(955,264),(839,264))
        project_screen(image,porthole_terminal(index,day,number,label,screen_ratio(quad)),quad)
    return image

# Per le scene senza plancia, una piccola didascalia posizionata in uno
# spazio libero del fotogramma, con colori e tipografia della scena stessa.
MISSION_LAYOUTS = {
    1:((2990,756),(174,184,184),'industrial'), 3:((2990,756),(184,211,228),'space'),
    5:((2990,756),(148,214,246),'space'), 7:((2990,756),(215,205,182),'space'),
    9:((2990,756),(220,210,174),'space'), 13:((300,782),(240,209,161),'landscape'),
    14:((300,782),(240,209,161),'landscape'), 28:((2990,756),(255,167,94),'industrial'),
    29:((2990,756),(143,206,227),'space'), 30:((2990,125),(246,179,117),'space'),
    31:((2900,775),(232,171,105),'industrial'), 32:((265,790),(185,205,224),'industrial'),
    33:((2850,790),(173,211,233),'industrial'), 34:((2890,790),(238,175,114),'industrial'),
    35:((2890,790),(240,211,162),'landscape'), 36:((2990,756),(162,217,248),'space'),
    37:((2990,125),(246,179,118),'space'), 38:((2990,756),(183,204,238),'space'),
    39:((2990,756),(255,171,116),'industrial'), 40:((2990,756),(174,169,244),'space'),
    41:((2990,756),(185,209,229),'space'), 42:((2990,125),(185,209,229),'space'),
    43:((2990,756),(185,209,229),'space'), 44:((2990,756),(185,209,229),'space'),
    45:((2990,756),(185,209,229),'space'),
}


DEEP_SPACE_IMAGES={1,3,5,7,9,28,29,30,36,37,38,39,40,41,42,43,44,45}


def deep_space_calendar(day,label,number):
    pos,rgb,_=MISSION_LAYOUTS[number]
    width,height=820,294
    accent=(*rgb,255); ink=(246,249,250,255)
    panel=orion_frame(width,height,rgb)
    d=ImageDraw.Draw(panel)
    # Titolo, giorno grande e mese/anno su una stessa griglia.
    d.text((29,27),'CALENDARIO TERRESTRE',font=font(23,True),fill=accent,anchor='lt')
    d.line((294,39,516,39),fill=(*rgb,110),width=2)
    fit_text(d,(26,60),f'{day.day:02d}',113,135,ink,True,anchor='lt')
    fit_text(d,(174,67),DAYS[day.weekday()],38,341,accent,True,anchor='lt')
    fit_text(d,(174,113),f'{MONTHS[day.month-1]} {day.year}',39,341,ink,True,anchor='lt')
    since=day.timetuple().tm_yday; total=(date(day.year+1,1,1)-date(day.year,1,1)).days
    d.line((30,177,518,177),fill=(*rgb,150),width=2)
    d.text((29,190),f'SETT. {day.isocalendar().week:02d}   /   GIORNO {since:03d} DI {total}',font=font(26),fill=accent,anchor='lt')
    if label:
        message=holiday_message(day,label)
        fit_text(d,(27,228),message,43,525,ink,True,anchor='lt')
    else:
        fit_text(d,(27,228),f'{total-since} GIORNI ALLA FINE DELL’ANNO',34,527,ink,True,anchor='lt')
    # Circonferenza orbitale calibrata sul progresso dell'anno, e immagine
    # illustrata della ricorrenza. I segmenti fanno da indicatore del calendario.
    cx,cy,r=680,145,116
    d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=(*rgb,65),width=2)
    for angle in range(0,360,15):
        a=radians(angle-90); inner=r-6 if angle%45 else r-12
        d.line([(cx+inner*cos(a),cy+inner*sin(a)),(cx+r*cos(a),cy+r*sin(a))],fill=(*rgb,125),width=2)
    d.arc((cx-r,cy-r,cx+r,cy+r),-90,-90+360*since/total,fill=accent,width=3)
    if label:
        place_festive_art(panel,label,(558,21,802,267))
    else:
        percent=round(100*since/total)
        d.text((cx,116),f'{percent}%',font=font(56,True),fill=ink,anchor='mm')
        d.text((cx,170),'ANNO TRASCORSO',font=font(24,True),fill=accent,anchor='mm')
    return panel,(3840-width-40,pos[1])


def scene_calendar(day,label,number):
    if number in DEEP_SPACE_IMAGES:
        return deep_space_calendar(day,label,number)
    pos,accent,style=MISSION_LAYOUTS[number]
    width,height=745,240
    panel=Image.new('RGBA',(width,height)); d=ImageDraw.Draw(panel)
    ink=(242,242,235,255); accent=(*accent,255)
    if style=='landscape':
        # Una data editoriale, discreta, con il tono dell'alba nel paesaggio.
        serif=font_path('DejaVuSerif.ttf')
        d.rounded_rectangle((0,0,width-1,height-1),radius=18,fill=(9,22,29,150))
        d.line((27,17,716,17),fill=accent,width=2)
        d.text((29,27),f'{day.day} {MONTHS[day.month-1].title()} {day.year}',font=ImageFont.truetype(serif,46),fill=ink)
        d.text((31,92),DAYS[day.weekday()].title(),font=ImageFont.truetype(serif,36),fill=accent)
        message=holiday_message(day,label).capitalize() if label else f'Settimana {day.isocalendar().week}'
        message_font=ImageFont.truetype(serif,30)
        while d.textlength(message,font=message_font)>width-(260 if label else 62):
            message_font=ImageFont.truetype(serif,message_font.size-1)
        d.text((31,161),message,font=message_font,fill=ink)
    else:
        d.rounded_rectangle((0,0,width-1,height-1),radius=13,fill=(3,8,14,174))
        if style=='industrial':
            d.polygon([(0,0),(155,0),(115,13),(0,13)],fill=accent)
            d.line((0,17,0,height-16,38,height-16),fill=accent,width=3)
        else:
            d.line((0,50,0,9,150,9),fill=accent,width=4)
            d.line((width-150,height-9,width-3,height-9,width-3,height-50),fill=accent,width=4)
        d.text((23,17),'REGISTRO DI BORDO',font=font(24,True),fill=accent)
        d.text((21,49),f'{day:%d.%m.%Y}',font=font(66,True),fill=ink)
        d.text((23,130),f'{DAYS[day.weekday()]}   /   SETT. {day.isocalendar().week:02d}',font=font(31),fill=accent)
        message=holiday_message(day,label) if label else f'GIORNO {day.timetuple().tm_yday} DELL’ANNO'
        fit_text(d,(23,175),message,39,545,ink,True)
    if label:
        place_festive_art(panel,label,(width-226,16,width-13,height-12))
    return panel,(3840-width-40,pos[1])

def space_background(size,seed):
    bg=Image.new('RGB',size,(2,6,14)); draw=ImageDraw.Draw(bg)
    rng=random.Random(seed)
    for _ in range(size[0]*size[1]//2200):
        x,y=rng.randrange(size[0]),rng.randrange(size[1]); v=rng.randint(35,160)
        r=rng.choices([0,1,2],[75,24,1])[0]
        draw.ellipse((x-r,y-r,x+r,y+r),fill=(v,min(v+9,255),min(v+24,255)))
    return bg

def render(number,day,atlas):
    original=Image.open(SOURCE/f'{number}.jpg').convert('RGB')
    label=holiday(day)
    if number not in WINDOWS:
        badge,pos=scene_calendar(day,label,number)
        original.paste(badge,pos,badge)
        return original
    # Pianeti distinti e ricorrenti nel ciclo di plance, tutti e otto presenti.
    index=list(WINDOWS).index(number)%8
    mask=Image.new('L',original.size); md=ImageDraw.Draw(mask)
    for pane in WINDOWS[number]: md.polygon([(x*4,y*4) for x,y in pane],fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(2))
    x0,y0,x1,y1=mask.getbbox(); w,h=x1-x0,y1-y0
    bg=space_background(original.size,number)
    planet=atlas[index].copy()
    factor=min(w*(.69 if index==5 else .58)/planet.width,h*(.93 if index in (4,5) else .90)/planet.height)
    planet=planet.resize((round(planet.width*factor),round(planet.height*factor)),Image.Resampling.LANCZOS)
    alpha=planet.convert("L").point(lambda p: min(255,p*12))
    centerx=int(x0+w*(.43 if number%2==0 else .57)); centery=int(y0+h*.51)
    if number==17:
        centerx,centery=1930,386
        planet.thumbnail((700,405)); alpha=planet.convert("L").point(lambda p: min(255,p*12))
    bg.paste(planet,(centerx-planet.width//2,centery-planet.height//2),alpha)
    image=Image.composite(bg,original,mask)
    return apply_terminals(image,number,index,day,label,atlas[index])

def load_atlas():
    img=Image.open(ROOT/'pianeti.png').convert('RGB')
    w,h=img.size; planets=[]
    for index in range(8):
        col,row=index%4,index//4
        bounds = [0,.24,.50,.75,1] if row else [0,.25,.50,.75,1]
        crop=img.crop((round(w*bounds[col]),h*row//2,round(w*bounds[col+1]),h*(row+1)//2))
        # Ritrovare il margine nero per inserire l'intero pianeta nel campo stellato.
        bright=crop.convert('L').point(lambda p:255 if p>18 else 0)
        box=bright.getbbox()
        if box: crop=crop.crop(box)
        planets.append(crop)
    return planets

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--date',type=date.fromisoformat,default=date.today()); parser.add_argument('--output',type=Path,default=TARGET); parser.add_argument('--only',type=int); parser.add_argument('--force',action='store_true'); args=parser.parse_args()
    stamp=ROOT/'ultimo-aggiornamento'; day=args.date
    if not args.only and args.output==TARGET and not args.force and stamp.exists() and stamp.read_text()==str(day): return
    atlas=load_atlas(); args.output.mkdir(parents=True,exist_ok=True)
    for number in ([args.only] if args.only else range(1,46)):
        image=render(number,day,atlas); target=args.output/f'{number}.jpg'; tmp=(ROOT if args.output==TARGET else args.output)/f'.render-{number}.tmp'
        image.save(tmp,format='JPEG',quality=94,subsampling=0); os.replace(tmp,target)
    if not args.only and args.output==TARGET: stamp.write_text(str(day))

if __name__=='__main__': main()


def orion_frame(width,height,rgb):
    """Vetro sfaccettato con riflessi con contorno luminoso: alone, doppia linea e angoli rifiniti."""
    S=3                                            # disegno ingrandito, poi ridotto: linee nitide
    accent=(*rgb,255)
    bright=tuple(round(c+(255-c)*.65) for c in rgb)

    def octagon(inset=0):
        pts=[(4,35),(35,4),(width-24,4),(width-4,24),(width-4,height-35),(width-35,height-4),(23,height-4),(4,height-23)]
        k=.414
        move=[(1,k),(k,1),(-k,1),(-1,k),(-1,-k),(-k,-1),(k,-1),(1,-k)]
        return [((x+mx*inset)*S,(y+my*inset)*S) for (x,y),(mx,my) in zip(pts,move)]

    size=(width*S,height*S)
    mask=Image.new('L',size); ImageDraw.Draw(mask).polygon(octagon(),fill=255)
    # lastra trasparente: tinta leggera, lo sfondo sfocato dietro fa il vetro
    gradient=Image.new('RGBA',size); gd=ImageDraw.Draw(gradient)
    for x in range(width):
        ratio=x/(width-1)
        tint=0.10+0.08*ratio
        color=tuple(round(6*(1-tint)+channel*tint) for channel in rgb)
        gd.rectangle((x*S,0,x*S+S-1,size[1]),fill=(*color,round(142-30*ratio)))
    gradient.putalpha(ImageChops.multiply(gradient.getchannel('A'),mask))
    panel=Image.new('RGBA',size)
    panel.alpha_composite(gradient)
    # riflessi morbidi, senza linee: luce dall'alto, chiarore nell'angolo e bordo che rifrange
    shine=Image.new('L',size,0); sd=ImageDraw.Draw(shine)
    top=max(1,round(height*.55))
    for y in range(top):
        sd.rectangle((0,y*S,size[0],y*S+S-1),fill=round(40*(1-y/top)**2))
    for y in range(height-30,height):
        sd.rectangle((0,y*S,size[0],y*S+S-1),fill=round(18*((y-height+30)/30)**2))
    spot=Image.new('L',size,0)
    ImageDraw.Draw(spot).ellipse((-width*.20*S,-height*.55*S,width*.55*S,height*.42*S),fill=30)
    shine=ImageChops.add(shine,spot.filter(ImageFilter.GaussianBlur(min(width,height)*.14*S)))
    rim=Image.new('L',size,0); rd=ImageDraw.Draw(rim)
    edge=octagon(3)
    rd.line([*edge,edge[0],edge[1]],fill=62,width=7*S,joint='curve')
    shine=ImageChops.add(shine,rim.filter(ImageFilter.GaussianBlur(5*S)))
    # grana finissima del vetro smerigliato
    grain=Image.effect_noise((width,height),22).resize(size,Image.Resampling.NEAREST).point(lambda v:max(0,v-128)//6)
    shine=ImageChops.add(shine,grain)
    white=Image.new('RGBA',size,(235,248,255,0)); white.putalpha(ImageChops.multiply(shine,mask))
    panel.alpha_composite(white)
    glow=Image.new('RGBA',size); gl=ImageDraw.Draw(glow)
    gl.ellipse(((width-263)*S,43*S,(width-32)*S,(height-22)*S),fill=(*rgb,40))
    glow=glow.filter(ImageFilter.GaussianBlur(38*S));glow.putalpha(ImageChops.multiply(glow.getchannel('A'),mask));panel.alpha_composite(glow)

    def trace(draw,points,fill,w):
        draw.line([*points,points[1]],fill=fill,width=round(w*S),joint='curve')

    ring=octagon()+[octagon()[0]]
    corners=[[(5,80),(5,35),(35,5),(225,5)],
             [(width-205,height-5),(width-35,height-5),(width-5,height-35),(width-5,height-81)]]
    corners=[[(x*S,y*S) for x,y in path] for path in corners]
    # alone: una luce morbida attorno a tutto il bordo, più forte sugli angoli
    light=Image.new('RGBA',size,(*rgb,0)); ld=ImageDraw.Draw(light)
    trace(ld,ring,(*rgb,115),3)
    for path in corners: ld.line(path,fill=(*rgb,215),width=5*S,joint='curve')
    panel.alpha_composite(light.filter(ImageFilter.GaussianBlur(2.5*S)))
    d=ImageDraw.Draw(panel)
    d.line(octagon(2.4)[:4],fill=(255,255,255,65),width=round(.6*S),joint='curve')      # spigolo del vetro illuminato
    trace(d,ring,(*rgb,205),.8)                                   # linea esterna
    trace(d,octagon(6)+[octagon(6)[0]],(*rgb,65),.5)               # filo interno
    for path in corners:                                           # angoli con anima chiara
        d.line(path,fill=accent,width=2*S,joint='curve')
        d.line(path,fill=(*bright,255),width=round(.7*S),joint='curve')
        for x,y in (path[0],path[-1]):
            d.ellipse((x-2.1*S,y-2.1*S,x+2.1*S,y+2.1*S),fill=(*bright,255))
    # tacche sugli altri due angoli
    for path in ([(width-62,9),(width-26,9),(width-9,26),(width-9,62)],[(9,height-60),(9,height-25),(25,height-9),(60,height-9)]):
        d.line([(x*S,y*S) for x,y in path],fill=(*bright,165),width=S,joint='curve')
    d.line([(25*S,(height-13)*S),(min(465,width-36)*S,(height-13)*S)],fill=(*rgb,100),width=S)
    d.line([(34*S,16*S),(228*S,16*S)],fill=(*rgb,75),width=S)
    return panel.resize((width,height),Image.Resampling.LANCZOS)
