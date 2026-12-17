"""Procedural fighter artwork and optional sprite playback."""
import math
import pygame
from .combat import ATTACKS

def draw_fighter(s, f, time):
    """Original stylized placeholder, built from shaded articulated shapes."""
    x,y=int(f.x),int(f.y); face=f.facing
    color=tuple(f.data['color']); accent=tuple(f.data['accent'])
    dark=tuple(max(0,int(c*.4)) for c in color); ink=(12,13,20)
    skin=(198,151,125); skin_shadow=(139,96,89); light=(228,181,148)
    crouch=25 if f.crouching else 0
    bob=int(math.sin(time*4+f.x*.01)*2) if f.on_ground else 0
    torso_y=y-125+crouch+bob
    stride=math.sin(f.walk_phase)*20 if abs(f.vx)>25 and f.on_ground else 0
    def point(dx,dy): return (int(x+dx*face),int(y+dy+crouch+bob))
    def limb(a,b,width,base,highlight):
        pygame.draw.line(s,ink,a,b,width+7); pygame.draw.line(s,base,a,b,width)
        pygame.draw.line(s,highlight,(a[0]-2,a[1]-1),(b[0]-2,b[1]-1),max(2,width//5))
        pygame.draw.circle(s,base,b,width//2)
    pygame.draw.ellipse(s,(8,9,12),(x-55,y-8,110,16))
    hip=point(0,-72); shoulder=point(0,-139); head=point(3,-169)
    knee1=point(-17+stride*.5,-39-crouch*.5); foot1=(int(x+(-23+stride)*face),y-5)
    knee2=point(16-stride*.5,-40-crouch*.5); foot2=(int(x+(25-stride)*face),y-5)
    attack=ATTACKS.get(f.attack_name)
    active=attack and attack.startup<=f.attack_time<attack.startup+attack.active
    if active and 'kick' in f.attack_name:
        knee2=point(39,-85); foot2=point(96,-96)
    limb(hip,knee1,21,dark,color); limb(knee1,foot1,16,dark,color)
    limb(hip,knee2,23,color,accent); limb(knee2,foot2,18,dark,color)
    pygame.draw.line(s,ink,foot1,(foot1[0]+14*face,foot1[1]),9)
    pygame.draw.line(s,ink,foot2,(foot2[0]+14*face,foot2[1]),9)
    # A tapered torso, layered shoulder plates and anatomy lines.
    points=[point(-28,-140),point(-18,-150),point(20,-150),point(30,-137),point(18,-74),point(-18,-74)]
    pygame.draw.polygon(s,ink,points)
    pygame.draw.polygon(s,color,[point(-23,-137),point(-16,-146),point(17,-146),point(25,-136),point(15,-79),point(-15,-79)])
    pygame.draw.polygon(s,dark,[point(-20,-134),point(-2,-128),point(-5,-84),point(-15,-79)])
    pygame.draw.line(s,accent,point(-14,-110),point(13,-110),3)
    pygame.draw.line(s,dark,point(0,-136),point(3,-117),2)
    pygame.draw.line(s,dark,point(-12,-119),point(14,-119),2)
    pygame.draw.circle(s,skin_shadow,point(-22,-136),12)
    pygame.draw.circle(s,skin,point(19,-137),13)
    elbow=point(28,-114); hand=point(37,-133)
    if f.blocking: elbow=point(22,-116); hand=point(22,-158)
    if active and ('punch' in f.attack_name or f.attack_name in ('uppercut','super')):
        elbow=point(43,-136); hand=point(90,-137)
    limb(point(18,-136),elbow,16,skin_shadow,skin)
    limb(elbow,hand,13,skin,light)
    pygame.draw.circle(s,dark,hand,8); pygame.draw.line(s,accent,(hand[0]-5,hand[1]),(hand[0]+5,hand[1]),2)
    # Neck, face, hair silhouette and a small eye for a directional read.
    pygame.draw.line(s,skin_shadow,point(2,-142),point(2,-155),13)
    pygame.draw.ellipse(s,ink,(head[0]-18,head[1]-23,36,48))
    pygame.draw.ellipse(s,skin,(head[0]-15,head[1]-20,30,42))
    pygame.draw.polygon(s,ink,[point(-15,-176),point(-18,-195),point(-8,-188),point(-5,-200),point(2,-190),point(11,-197),point(18,-177),point(8,-181),point(3,-174)])
    pygame.draw.line(s,(238,225,205),point(7,-170),point(14,-171),2)
    if f.hit_stun>0: pygame.draw.circle(s,(255,230,190),point(0,-120),9,2)


def animation_state(fighter):
    """Choose an animation from game state without changing combat rules."""
    if fighter.health <= 0: return 'knockout'
    if fighter.hit_stun > 0: return 'hit'
    if fighter.attack_name: return fighter.attack_name
    if fighter.dodge_time > 0: return 'dodge'
    if not fighter.on_ground: return 'jump'
    if fighter.crouching and fighter.blocking: return 'crouch_block'
    if fighter.crouching: return 'crouch'
    if fighter.blocking: return 'block'
    if abs(fighter.vx) > 25: return 'walk'
    return 'idle'


def animation_time(fighter, clip, state, time):
    """Fit a non-looping attack clip to the exact combat attack timeline.

    Artists place the contact pose at the fraction corresponding to
    startup / (startup + active + recovery). Combat remains authoritative.
    """
    if state in ATTACKS and fighter.attack_name == state:
        attack = ATTACKS[state]
        total = attack.startup + attack.active + attack.recovery
        return min(clip.duration, fighter.attack_time / total * clip.duration)
    if state == 'walk':
        # Advance the cycle with distance travelled, not wall-clock time: the
        # feet slow down as the fighter slows down and stop when movement stops.
        return fighter.walk_phase * clip.duration / (2 * math.pi)
    return time


def draw_sprite_or_fighter(surface, fighter, time, library):
    key = fighter.data.get('_asset_key', '')
    state = animation_state(fighter)
    clip = library.get(key, state)
    if clip is None and state == 'crouch_block': clip = library.get(key, 'crouch')
    # Do not disguise a missing action by showing an unrelated static portrait.
    if clip is None:
        draw_fighter(surface, fighter, time)
        return
    # Keep the shadow on the arena floor as the fighter jumps. A smaller,
    # fainter shadow gives a useful visual cue for height without changing
    # physics or the bottom-center sprite anchor.
    from .settings import GROUND
    height = max(0, GROUND - fighter.y) if not fighter.on_ground else 0
    shadow_y = GROUND if not fighter.on_ground else fighter.y
    shadow_width = max(30, int(106 - height * .15))
    shadow = pygame.Surface((shadow_width, 18), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (8, 9, 12, max(35, int(140 - height * .3))), shadow.get_rect())
    surface.blit(shadow, (int(fighter.x - shadow_width / 2), int(shadow_y) - 9))
    frame = library.render_frame(clip, animation_time(fighter, clip, state, time), fighter.facing)
    # A small grounded bob adds life to the existing artwork. It deliberately
    # leaves attacks and airborne poses anchored to their combat positions.
    bob = 0
    if state == 'idle': bob = round(2 * math.sin(time * 3))
    elif state == 'walk': bob = -round(3 * abs(math.sin(fighter.walk_phase)))
    surface.blit(frame, frame.get_rect(midbottom=(int(fighter.x), int(fighter.y) + bob)))
