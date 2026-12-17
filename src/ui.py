"""Typography, menus, and fight HUD."""
import math
from functools import lru_cache
import pygame
from .settings import WIDTH, HEIGHT, ROOT
WHITE=(235,232,224); MUTED=(146,151,161); RED=(225,65,75); BLUE=(65,167,215); GOLD=(226,185,105)

@lru_cache(maxsize=48)
def _font(size, bold):
    return pygame.font.SysFont("arial", size, bold=bold)

def text(s, value, size, color, x, y, center=False, bold=False):
    font=_font(size,bold)
    image=font.render(str(value),True,color)
    rect=image.get_rect(center=(x,y)) if center else image.get_rect(topleft=(x,y))
    s.blit(image,rect)

@lru_cache(maxsize=1)
def _menu_background():
    try:
        image=pygame.image.load(str(ROOT / 'assets' / 'backgrounds' / 'menu_original.png'))
        return pygame.transform.smoothscale(image.convert(),(WIDTH,HEIGHT))
    except (pygame.error, OSError):
        fallback=pygame.Surface((WIDTH,HEIGHT)); fallback.fill((11,14,22))
        return fallback

@lru_cache(maxsize=1)
def _menu_shade():
    shade=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA)
    pygame.draw.rect(shade,(5,7,13,205),(0,0,520,HEIGHT))
    pygame.draw.polygon(shade,(5,7,13,155),[(520,0),(640,0),(520,HEIGHT)])
    pygame.draw.rect(shade,(5,7,13,150),(0,665,WIDTH,55))
    return shade

def menu(s, selected, time, difficulty='Normal', quality='MEDIUM'):
    s.blit(_menu_background(),(0,0)); s.blit(_menu_shade(),(0,0))
    text(s,'SHADOW',54,WHITE,56,36,bold=True)
    text(s,'INSTINCT',54,RED,56,87,bold=True)
    pygame.draw.line(s,(174,55,63),(60,157),(360,157),2)
    text(s,'FIGHT FOR YOUR OWN LEGEND',13,GOLD,61,169,bold=True)
    options=['VS COMPUTER','LOCAL VERSUS','TRAINING','DIFFICULTY','CONTROLS','STORY MODE','GRAPHICS','QUIT']
    details=['Challenge a computer opponent','Two players: keyboard or controllers','Sharpen your techniques','Change the opponent difficulty','Review the control guide','Coming soon','Change visual quality','Exit Shadow Instinct']
    for i,label in enumerate(options):
        y=215+i*50
        if i==selected:
            pygame.draw.polygon(s,(150,43,53),[(49,y-3),(465,y-3),(450,y+37),(49,y+37)])
            pygame.draw.polygon(s,(236,83,86),[(49,y-3),(55,y-3),(55,y+37),(49,y+37)])
            text(s,'›',25,WHITE,65,y-1,bold=True)
        text(s,label,20,WHITE if i==selected else (193,197,201),91,y+3,bold=True)
        if i==3: text(s,difficulty.upper(),13,GOLD,350,y+8,bold=True)
        if i==5: text(s,'SOON',13,GOLD,350,y+8,bold=True)
        if i==6: text(s,quality,13,GOLD,350,y+8,bold=True)
    text(s,details[selected],16,WHITE,55,638)
    text(s,'UP / DOWN  SELECT     ENTER  CONFIRM',14,(207,210,213),55,681,bold=True)
    # Subtle foreground embers are visual only and do not affect game timing.
    for i in range(18):
        x=int(530+(i*97+time*19)%700); y=int((i*71-time*30)%640)
        pygame.draw.circle(s,(171,75+(i%4)*12,50),(x,y),1+(i%3==0))

def hud(s, fighters, timer, wins, round_no):
    for i,f in enumerate(fighters):
        x=55 if i==0 else 745
        pygame.draw.rect(s,(13,15,20),(x,35,480,37),border_radius=3)
        ratio=max(0,f.health/f.data['health']); w=int(472*ratio)
        pygame.draw.rect(s,RED if i==0 else BLUE,(x+4 if i==0 else x+476-w,39,w,29),border_radius=2)
        text(s,f.data['name'],17,WHITE,x,78,bold=True)
        for j in range(2): pygame.draw.circle(s,GOLD if j<wins[i] else (71,72,76),(x+10+j*20,112),6)
    text(s,f"{max(0,int(timer+0.999)):02}",44,WHITE,640,51,center=True,bold=True)
    text(s,f"ROUND {round_no}",15,GOLD,640,92,center=True,bold=True)
