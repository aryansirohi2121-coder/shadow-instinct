"""Configurable attacks and active-frame collision rules."""
from dataclasses import dataclass
import pygame

@dataclass(frozen=True)
class Attack:
    damage: int
    reach: int
    startup: float
    active: float
    recovery: float
    knockback: float
    height: str = "high"
    energy_cost: int = 0
    cooldown: float = 0

ATTACKS = {
    "light_punch": Attack(45, 75, .07, .10, .20, 180),
    "heavy_punch": Attack(85, 86, .16, .11, .34, 330, "mid"),
    "light_kick": Attack(55, 102, .10, .12, .24, 220, "low"),
    "heavy_kick": Attack(95, 120, .20, .13, .39, 400, "mid"),
    "uppercut": Attack(100, 75, .15, .10, .36, 300, "mid"),
    "super": Attack(180, 140, .24, .15, .58, 500, "mid", 65, 3),
}

# Strings are original moves. Inputs are action names so both players' key
# bindings and custom controls work without special cases.
# (current move, next button, current string length): (display name, next length)
COMBO_LINKS = {
    ('light_punch', 'light_punch', 1): ('TWIN FANG', 2),
    ('light_punch', 'heavy_punch', 2): ('TWIN FANG FINISH', 3),
    ('light_punch', 'heavy_punch', 1): ('RISING FURY', 2),
    ('heavy_punch', 'heavy_kick', 2): ('RISING FURY FINISH', 3),
    ('light_kick', 'heavy_kick', 1): ('SHADOW KICKS', 2),
}

def attack_box(fighter):
    attack = ATTACKS.get(fighter.attack_name)
    if not attack or not (attack.startup <= fighter.attack_time < attack.startup + attack.active):
        return None
    x = fighter.x + 24 if fighter.facing == 1 else fighter.x - 24 - attack.reach
    y = fighter.y - (88 if attack.height == "low" else 155)
    return pygame.Rect(int(x), int(y), attack.reach, 54)

def resolve_hit(attacker, defender):
    box = attack_box(attacker)
    if box is None or attacker.attack_connected or defender.dodge_time > 0 or not box.colliderect(defender.hurtbox()):
        return None
    attacker.attack_connected = True
    attack = ATTACKS[attacker.attack_name]
    blocked = defender.blocking and defender.on_ground and (defender.crouching == (attack.height == "low"))
    perfect = blocked and defender.perfect_window > 0
    if perfect:
        defender.counter_window = .6
    guard_broken = False
    if blocked:
        defender.perfect_window = 0
        defender.guard = max(0.0, defender.guard - (0 if perfect else attack.damage * .35))
        defender.notice = 'PERFECT GUARD' if perfect else 'GUARD'
        defender.notice_time = .65
        if defender.guard <= 0:
            guard_broken = True
            defender.guard_break = .8
            defender.guard = 35.0
            defender.blocking = False
            blocked = False
            defender.notice = 'GUARD BREAK'
            defender.notice_time = 1.0
    counter = not blocked and attacker.counter_window > 0
    if counter:
        attacker.counter_window = 0
        attacker.notice = 'GUARD COUNTER'; attacker.notice_time = .8
    modifier = (1.15 if counter else 1) * (1.2 if attacker.rage_time > 0 else 1) * (1.25 if attacker.ability_time > 0 and attacker.data.get('ability_type') == 'power' else 1.1 if attacker.ability_time > 0 else 1)
    defense = .75 if defender.ability_time > 0 and defender.data.get('ability_type') in ('armor','guard') else 1
    damage = 0 if perfect else max(1, round(attack.damage * attacker.data["power"] * modifier * defense * (.10 if blocked else 1)))
    defender.health = max(0, defender.health - damage)
    defender.vx = attacker.facing * attack.knockback * (.35 if blocked else 1)
    defender.hit_stun = 0 if blocked else .22
    defender.block_stun = (.05 if perfect else .12) if blocked else 0
    if blocked: defender.guard_low_locked = defender.crouching
    # Uppercuts launch; airborne follow-ups add a smaller lift, capped per jump.
    if not blocked and attacker.attack_name == 'uppercut' and defender.juggle_hits < 2:
        defender.vy = -560 if defender.on_ground else -300
        defender.on_ground = False
        defender.juggle_hits += 1
    attacker.energy = min(100, attacker.energy + (6 if blocked else 16))
    defender.energy = min(100, defender.energy + (8 if blocked else 10))
    defender.rage = min(100, defender.rage + (4 if blocked else 15))
    if not blocked:
        attacker.combo = attacker.combo + 1 if attacker.combo_timer > 0 else 1
        attacker.combo_timer = 1.0
    return {"damage": damage, "blocked": blocked, "perfect": perfect, "guard_broken": guard_broken, "counter": counter, "x": defender.x, "y": defender.y - 110}
