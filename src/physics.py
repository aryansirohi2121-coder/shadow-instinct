"""Simple arcade movement and fighter separation."""
from .settings import GRAVITY, GROUND

def move(fighter, dt):
    if fighter.on_ground and fighter.hit_stun <= 0:
        fighter.wall_bounced = False
    fighter.vy += GRAVITY * dt
    fighter.x += fighter.vx * dt
    fighter.y += fighter.vy * dt
    if fighter.x < 60 or fighter.x > 1220:
        fighter.x = max(60, min(1220, fighter.x))
        if fighter.hit_stun > 0 and not fighter.wall_bounced:
            fighter.vx *= -.4
            fighter.wall_bounced = True
        else:
            fighter.vx = 0
    landed = fighter.y >= GROUND and not fighter.on_ground
    if fighter.y >= GROUND:
        fighter.y = GROUND
        fighter.vy = 0
        fighter.on_ground = True
        if landed:
            fighter.juggle_hits = 0
            fighter.wall_bounced = False
    else:
        fighter.on_ground = False
    return landed

def separate(a, b):
    if abs(a.y-b.y) > 145:
        return
    distance = abs(a.x-b.x)
    if distance < 65:
        direction = 1 if a.x <= b.x else -1
        overlap = (65-distance)/2
        a.x = max(60, min(1220, a.x-direction*overlap))
        b.x = max(60, min(1220, b.x+direction*overlap))
