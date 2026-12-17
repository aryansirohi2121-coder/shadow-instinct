"""Procedural, bounded impact effects; all parameters are in data/effects.json."""
import math
import random
from functools import lru_cache
import pygame
from .settings import load_data

@lru_cache(maxsize=32)
def glow(color, size):
    """Build a small reusable soft glow once per color and size."""
    layer = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
    for radius in range(size, 0, -3):
        alpha = max(1, int(4 * (1 - radius / size)))
        pygame.draw.circle(layer, (*color, alpha), (size, size), radius)
    return layer

class Effects:
    def __init__(self, config=None):
        self.config = config if config is not None else load_data('effects.json')
        self.particles = []
        self.shake = 0.0
        self.rings = []
        self.flashes = []
        self.last_impact = None

    def burst(self, x, y, color, count=14, direction=0, upward=False, dust=False):
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(55, 260 if not dust else 110)
            vx = math.cos(angle)*speed + direction*speed*.45
            vy = -abs(math.sin(angle)*speed) - (110 if upward else 30) if upward or dust else math.sin(angle)*speed-40
            self.particles.append([x, y, vx, vy, random.uniform(.18,.48), color])
        self.particles = self.particles[-int(self.config.get('particle_limit',180)):]

    def impact(self, x, y, blocked=False, heavy=False):
        # Compatibility for existing callers and older tests.
        color = (120,200,255) if blocked else ((255,210,120) if heavy else (255,235,200))
        duration = .18 if heavy else .12
        self.rings.append([x,y,duration,duration,color])
        self.rings = self.rings[-12:]

    def contact(self, x, y, attack, result, facing, quality, character_color):
        """Create effects only after combat confirms a hit; return hit-stop seconds."""
        if result.get('guard_broken'): kind='guard_break'
        elif result.get('perfect'): kind='perfect'
        elif result.get('blocked'): kind='block'
        elif result.get('counter'): kind='counter'
        else: kind=attack if attack in self.config['impacts'] else 'light_punch'
        self.last_impact=kind
        spec=self.config['impacts'][kind]
        setting=self.config['quality'].get(quality,self.config['quality']['MEDIUM'])
        color=tuple(character_color) if attack=='super' and kind=='super' else tuple(spec['color'])
        count=max(1,round(spec['particles']*setting['particles']))
        self.burst(x,y,color,count,facing,attack=='uppercut')
        if attack=='heavy_kick' and not result.get('blocked'):
            self.burst(x,y+38,(145,130,118),max(1,count//3),facing,dust=True)
        size=spec['size']; life=.10 if size < 25 else .18
        self.flashes.append([x,y,life,life,color,size,setting.get('glow',False),kind])
        self.flashes=self.flashes[-12:]
        if size >= 28 or kind in ('block','perfect'):
            self.rings.append([x,y,life,life,color]); self.rings=self.rings[-12:]
        self.shake=max(self.shake,spec['shake']*setting['shake'])
        return spec['hitstop']

    def ground_impact(self, x, y, quality, direction=0):
        count={'LOW':3,'MEDIUM':7,'HIGH':12}.get(quality,7)
        self.burst(x,y,(156,145,130),count,direction,dust=True)

    def update(self, dt):
        self.shake=max(0,self.shake-dt*30)
        for ring in self.rings: ring[2]-=dt
        self.rings=[r for r in self.rings if r[2]>0]
        for flash in self.flashes: flash[2]-=dt
        self.flashes=[f for f in self.flashes if f[2]>0]
        for p in self.particles:
            p[0]+=p[2]*dt; p[1]+=p[3]*dt; p[3]+=500*dt; p[4]-=dt
        self.particles=[p for p in self.particles if p[4]>0]

    def draw(self, surface):
        for x,y,life,total,color,size,use_glow,kind in self.flashes:
            if use_glow:
                img=glow(color,size); surface.blit(img,(int(x-size),int(y-size)),special_flags=pygame.BLEND_RGBA_ADD)
            r=max(2,int(size*.36*life/total)); pos=(int(x),int(y))
            pygame.draw.circle(surface,(255,245,223),pos,r)
            if kind in ('counter','perfect','guard_break'):
                pygame.draw.line(surface,color,(pos[0]-size,pos[1]),(pos[0]+size,pos[1]),2)
                pygame.draw.line(surface,color,(pos[0],pos[1]-size),(pos[0],pos[1]+size),2)
        for x,y,life,total,color in self.rings:
            radius=int(8+(1-life/total)*38)
            pygame.draw.circle(surface,color,(int(x),int(y)),radius,2)
        for x,y,vx,vy,life,color in self.particles:
            length=min(12,max(2,int(math.hypot(vx,vy)*.025)))
            speed=max(1,math.hypot(vx,vy))
            pygame.draw.line(surface,color,(int(x),int(y)),(int(x-vx/speed*length),int(y-vy/speed*length)),2 if life>.25 else 1)

    def draw_attack_trail(self, surface, fighter):
        from .combat import ATTACKS
        attack=ATTACKS.get(fighter.attack_name)
        if not attack or not attack.startup <= fighter.attack_time < attack.startup+attack.active: return
        kick='kick' in fighter.attack_name
        x=int(fighter.x+fighter.facing*(55 if kick else 45)); y=int(fighter.y-(90 if attack.height=='low' else 135))
        width=100 if fighter.attack_name=='heavy_kick' else 74
        pygame.draw.arc(surface,(255,175,85) if kick else (165,215,255),(x-width//2,y-27,width,54),.2,2.8,3)
