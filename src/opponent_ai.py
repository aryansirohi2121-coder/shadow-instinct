"""A small finite-state opponent with fair reaction delays."""
import random
from .combat import ATTACKS

class OpponentAI:
    def __init__(self, difficulty="Normal"):
        self.difficulty = difficulty
        self.timer = 0
        self.state = "approach"
        self.action = {}

    def update(self, me, opponent, dt):
        self.timer -= dt
        if self.timer > 0:
            return self.action
        reaction = {"Easy": .55, "Normal": .32, "Hard": .18}[self.difficulty]
        self.timer = reaction + random.uniform(0, .12)
        distance = abs(me.x-opponent.x)
        toward = "right" if opponent.x > me.x else "left"
        away = "left" if toward == "right" else "right"
        chance = random.random()
        if opponent.attack_name and distance < 150 and chance < {"Easy":.20,"Normal":.45,"Hard":.65}[self.difficulty]:
            attack = ATTACKS[opponent.attack_name]
            self.state, self.action = "block", {"block": True, "crouch": attack.height == 'low'}
        elif me.energy >= 30 and me.ability_cooldown <= 0 and not me.attack_name and chance < .15:
            self.state, self.action = "special", {"special": True}
        elif distance > 130:
            self.state, self.action = "approach", {toward: True}
        elif distance < 85 and chance < .18:
            self.state, self.action = "retreat", {away: True}
        elif chance < {"Easy":.45,"Normal":.72,"Hard":.90}[self.difficulty]:
            self.state, self.action = "attack", {random.choice(["light_punch","heavy_punch","light_kick","heavy_kick"]): True}
        else:
            self.state, self.action = "guard", {"block": True}
        return self.action
