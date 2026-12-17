"""Original procedural industrial arena, drawn in layered depth."""
import math
from functools import lru_cache
import pygame
from .settings import WIDTH, HEIGHT, GROUND, ROOT

def _draw_base(s, time):
    s.fill((10,13,20))
    for y in range(0, GROUND, 4):
        c = int(12 + y/80)
        pygame.draw.rect(s, (c,c+3,c+8), (0,y,WIDTH,4))
    for x in range(0, WIDTH, 160):
        pygame.draw.rect(s,(24,29,37),(x,90,12,370))
        pygame.draw.line(s,(38,43,48),(x,110),(x+150,390),3)
        pygame.draw.line(s,(38,43,48),(x+150,110),(x,390),3)
    for x in (180, 640, 1100):
        glow=pygame.Surface((400,520),pygame.SRCALPHA)
        pygame.draw.polygon(glow,(148,174,200,11),[(185,0),(215,0),(390,510),(10,510)])
        s.blit(glow,(x-200,45))
        pygame.draw.rect(s,(141,152,158),(x-26,43,52,9),border_radius=3)
        pygame.draw.rect(s,(244,228,187),(x-19,51,38,4))
    for x in range(0,WIDTH,24):
        h=18+int(7*math.sin(x*.11))
        pygame.draw.circle(s,(12,15,19),(x,455-h),8)
        pygame.draw.rect(s,(12,15,19),(x-8,455-h,16,h+20))
    pygame.draw.rect(s,(50,53,55),(0,470,WIDTH,8))
    pygame.draw.rect(s,(14,17,22),(0,478,WIDTH,HEIGHT-478))
    pygame.draw.polygon(s,(31,33,35),[(0,GROUND),(WIDTH,GROUND),(WIDTH,HEIGHT),(0,HEIGHT)])
    for y in (600,630,675,715): pygame.draw.line(s,(49,48,46),(0,y),(WIDTH,y),2)
    for x in range(-400,1700,160): pygame.draw.line(s,(42,42,41),(640+(x-640)*.5,GROUND),(x,HEIGHT),2)
    pygame.draw.line(s,(137,62,49),(0,GROUND),(WIDTH,GROUND),3)
    for x in range(70,WIDTH,150):
        a=100+int(50*math.sin(time*2+x))
        pygame.draw.circle(s,(a,56,35),(x,485),3)

@lru_cache(maxsize=1)
def _base():
    path = ROOT / 'assets' / 'backgrounds' / 'underground_original.png'
    try:
        return pygame.transform.smoothscale(pygame.image.load(str(path)).convert(), (WIDTH, HEIGHT))
    except (pygame.error, OSError):
        surface = pygame.Surface((WIDTH, HEIGHT))
        _draw_base(surface, 0)
        return surface

@lru_cache(maxsize=1)
def _ambient_light():
    layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.polygon(layer, (90, 150, 220, 16), [(1000, 10), (1080, 10), (1260, 500), (830, 500)])
    pygame.draw.polygon(layer, (230, 55, 30, 12), [(180, 10), (240, 10), (440, 500), (0, 500)])
    return layer

def draw_arena(surface, time, quality='MEDIUM'):
    """Blit cached architectural layers, then animate distant spectators."""
    surface.blit(_base(), (0, 0))
    # A separate translucent layer moves in front of the static background.
    if quality != 'LOW':
        drift = int(math.sin(time * .55) * 28)
        surface.blit(_ambient_light(), (drift, 0))
    # Gentle, inexpensive floating sparks over the cached painted backdrop.
    for i in range(20):
        x=int((i*179 + time*13)%WIDTH); y=int((i*97-time*17)%560)
        pygame.draw.circle(surface,(153,91,55),(x,y),1)

@lru_cache(maxsize=3)
def _themed_base(name):
    """Draw each original procedural backdrop once, outside the game loop."""
    path = ROOT / 'assets' / 'backgrounds' / (name + '_original.png')
    try:
        return pygame.transform.smoothscale(pygame.image.load(str(path)).convert(), (WIDTH, HEIGHT))
    except (pygame.error, OSError):
        pass
    s = pygame.Surface((WIDTH, HEIGHT))
    if name == 'neon':
        s.fill((10, 15, 32))
        pygame.draw.circle(s, (48, 39, 72), (1020, 115), 70)
        for i, x in enumerate(range(0, WIDTH, 88)):
            height = 120 + (i * 71 % 210)
            pygame.draw.rect(s, (19, 24, 42), (x, 470-height, 80, height))
            for yy in range(490-height, 450, 28):
                for xx in range(x+10, x+70, 20):
                    if (xx+yy)//20 % 3: pygame.draw.rect(s, (47, 77, 99), (xx, yy, 7, 10))
            pygame.draw.rect(s, (31, 110, 146) if i % 2 else (154, 44, 92), (x+10, 465-height, 45, 4))
        pygame.draw.rect(s,(21,29,39),(0,470,WIDTH,HEIGHT-470))
        pygame.draw.line(s,(75,109,126),(0,GROUND),(WIDTH,GROUND),3)
        for y in (610,650,700): pygame.draw.line(s,(35,68,80),(0,y),(WIDTH,y),2)
    elif name == 'temple':
        s.fill((99, 67, 78))
        pygame.draw.circle(s,(227,151,108),(930,180),95)
        for i in range(0, WIDTH, 260):
            pygame.draw.polygon(s,(57,58,76),[(i-180,490),(i+100,200+(i%3)*30),(i+380,490)])
            pygame.draw.polygon(s,(37,42,57),[(i-150,490),(i+60,320),(i+300,490)])
        pygame.draw.rect(s,(42,29,35),(200,305,880,175))
        pygame.draw.polygon(s,(29,25,34),[(150,310),(300,255),(980,255),(1130,310),(1050,300),(230,300)])
        for x in range(240,1060,130): pygame.draw.rect(s,(99,53,48),(x,310,18,170))
        pygame.draw.rect(s,(61,49,47),(0,480,WIDTH,240))
        for y in (GROUND,620,670): pygame.draw.line(s,(91,74,66),(0,y),(WIDTH,y),3)
    else:
        s.fill((53, 19, 28))
        pygame.draw.circle(s,(126,48,48),(640,180),125)
        for i in range(0,WIDTH,160):
            pygame.draw.polygon(s,(43,26,34),[(i-120,500),(i+35,230+(i%4)*25),(i+210,500)])
        pygame.draw.rect(s,(43,33,34),(0,480,WIDTH,240))
        for x in range(0, WIDTH, 140):
            pygame.draw.lines(s,(85,57,52),False,[(x,HEIGHT),(x+30,650),(x+5,625),(x+45,GROUND)],2)
    return s

def draw_named_arena(surface, time, name='underground', quality='MEDIUM'):
    if name == 'underground':
        draw_arena(surface, time, quality)
        return
    surface.blit(_themed_base(name), (0, 0))
    count = {'LOW': 10, 'MEDIUM': 25, 'HIGH': 45}.get(quality, 25)
    if name == 'neon':
        for i in range(count):
            x=(i*103 - int(time*45))%WIDTH; y=(i*73+int(time*330))%HEIGHT
            pygame.draw.line(surface,(104,155,190),(x,y),(x-5,y+17),1)
        for i in range(count // 3):
            x=(i*197)%WIDTH; y=500+(i*43)%200
            radius=int((time*18+i*7)%13)
            if radius: pygame.draw.ellipse(surface,(67,120,145),(x-radius,y-radius//4,radius*2,max(2,radius//2)),1)
    elif name == 'temple':
        for i in range(count):
            x=int((i*131 + time*35 + 30*math.sin(time+i))%WIDTH); y=int((i*83 + time*(25+i%4*7))%HEIGHT)
            pygame.draw.ellipse(surface,(203,76+i%3*20,35),(x,y,8,4))
    else:
        for i in range(count):
            x=int((i*137 + time*15 + 12*math.sin(time+i))%WIDTH); y=int((i*61-time*(18+i%5*5))%GROUND)
            pygame.draw.circle(surface,(220,105+i%4*20,48),(x,y),1+i%2)
