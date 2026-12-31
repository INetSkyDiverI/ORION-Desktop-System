"""Glifi geometrici ORION su griglia 14 × 20."""
import math
paths={
'0':'3,0 11,0 14,3 14,17 11,20 3,20 0,17 0,3 3,0',
'1':'2,5 7,0 8,0 8,20',
'2':'0,3 3,0 11,0 14,3 14,7 11,10 3,10 0,13 0,20 14,20',
'3':'0,0 11,0 14,3 14,7 11,10 5,10;11,10 14,13 14,17 11,20 0,20',
'4':'11,20 11,0 9,0 0,11 0,13 14,13',
'5':'14,0 0,0 0,9 11,9 14,12 14,17 11,20 0,20',
'6':'13,0 3,0 0,3 0,17 3,20 11,20 14,17 14,12 11,9 0,9',
'7':'0,0 14,0 14,3 5,16 5,20',
'8':'3,10 0,7 0,3 3,0 11,0 14,3 14,7 11,10 3,10 0,13 0,17 3,20 11,20 14,17 14,13 11,10',
'9':'1,20 11,20 14,17 14,3 11,0 3,0 0,3 0,8 3,11 14,11',
'R':'0,20 0,0 11,0 14,3 14,8 11,11 0,11;6,11 14,20',
'I':'7,0 7,20',
'N':'0,20 0,0 14,20 14,0',
':':'7,5 7,6;7,14 7,15',
' ':'',                                                    # due punti spenti
'%':'0,19 14,1'}
paths['O']=paths['0']
def write(g,center,y,value,height,spacing=6,rgb=(246,249,250),weight=1.95,alpha=1):
    widths=[6 if ch in 'I: ' else 14 for ch in value]
    g.save()
    g.translate(center-(sum(widths)+spacing*(len(value)-1))*height/40,y)
    g.scale(height/20,height/20)
    g.set_line_width(weight)
    g.set_source_rgba(*(v/255 for v in rgb),alpha)
    for ch,width in zip(value,widths):
        g.save()
        g.translate((width-14)/2,0)
        g.new_path()
        for part in paths[ch].split(';'):
            for point in part.split():
                g.line_to(*map(float,point.split(',')))
            g.new_sub_path()
        g.stroke()
        if ch=='%':
            for x,y0 in ((2,4),(12,16)):
                g.arc(x,y0,2.1,0,math.tau)
                g.stroke()
        g.restore()
        g.translate(width+spacing,0)
    g.restore()

# Marchio NetSkyDiver: tratti aperti, spigoli smussati e svasatura in avanti.
logo_paths={
    'N':(18,'0,24 0,0 4,0 14,17 14,0 18,0 18,24 14,24 4,7 4,24'),
    'e':(15,'15,24 4,24 0,20 0,11 4,7 12,7 15,10 15,17 4,17 4,19 6,21 15,21;4,14 11,14 11,11 10,10 6,10 4,12'),
    't':(10,'1,2 5,2 5,7 11,7 11,10 5,10 5,19 7,21 11,21 11,24 5,24 1,20 1,10 0,10 0,7 1,7'),
    'S':(18,'18,0 15,4 6,4 4,6 4,9 6,11 14,11 18,15 18,20 14,24 0,24 3,20 12,20 14,18 14,16 12,14 4,14 0,10 0,4 4,0'),
    'k':(15,'0,0 4,0 4,14 6,14 11,7 16,7 9,15 16,24 11,24 6,17 4,17 4,24 0,24'),
    'y':(15,'0,7 4,7 4,18 6,20 11,20 11,7 15,7 15,26 11,30 1,30 4,27 9,27 11,25 11,23 4,23 0,19'),
    'D':(18,'0,0 12,0 18,6 18,18 12,24 0,24;4,4 4,20 10,20 14,16 14,8 10,4'),
    'i':(4,'0,7 4,7 4,24 0,24;0,0 4,0 4,4 0,4'),
    'v':(16,'0,7 4,7 8,19 12,7 16,7 10,24 6,24'),
    'r':(11,'0,24 0,11 4,7 12,7 10,10 6,10 4,12 4,24')
}

def wordmark(g):
    import cairo
    g.save()
    g.translate(24,62)
    g.transform(cairo.Matrix(1.055,0,-.12,1.42,0,0))
    g.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    g.set_source_rgb(185/255,209/255,229/255)
    for ch in 'NetSkyDiver':
        width,contours=logo_paths[ch]
        g.new_path()
        for contour in contours.split(';'):
            g.new_sub_path()
            for point in contour.split():
                g.line_to(*map(float,point.split(',')))
            g.close_path()
        g.fill()
        g.translate(width+4.4,0)
    g.restore()
