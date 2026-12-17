"""Fighter state, input buffer, and movement."""
import pygame
from .combat import ATTACKS, COMBO_LINKS
from .physics import move
from .settings import GROUND

class Fighter:
    def __init__(self, data, x):
        self.data=data; self.x=float(x); self.y=float(GROUND); self.vx=self.vy=0.0
        self.health=data["health"]; self.facing=1; self.on_ground=True
        self.blocking=self.crouching=False; self.attack_name=None; self.attack_time=0.0
        self.attack_connected=False; self.hit_stun=0.0; self.walk_phase=0.0
        self.energy=0; self.rage=0; self.rage_time=0.0; self.rage_cooldown=0.0
        self.ability_time=0.0; self.ability_cooldown=0.0; self.dodge_time=0.0; self.dodge_cooldown=0.0
        self.cooldowns={name:0.0 for name in ATTACKS}; self.combo=0; self.combo_timer=0.0
        self.buffer_name=None; self.buffer_time=0.0; self.previous={}
        self.juggle_hits=0; self.wall_bounced=False
        self.string_length=0; self.string_name=""; self.string_display=0.0
        self.guard=100.0; self.guard_break=0.0; self.block_stun=0.0
        self.perfect_window=0.0; self.counter_window=0.0; self.guard_low_locked=False
        self.notice=""; self.notice_time=0.0
    def hurtbox(self):
        height=105 if self.crouching and self.on_ground else 170
        return pygame.Rect(int(self.x-29),int(self.y-height),58,height)
    def start_attack(self,name):
        attack=ATTACKS.get(name)
        if attack and not self.attack_name and self.hit_stun<=0 and self.health>0 and self.energy>=attack.energy_cost and self.cooldowns[name]<=0:
            self.energy-=attack.energy_cost; self.cooldowns[name]=attack.cooldown
            self.attack_name,self.attack_time,self.attack_connected=name,0.0,False
            return True
        return False
    def update(self,controls,dt):
        for field in ('hit_stun','rage_time','rage_cooldown','ability_time','ability_cooldown','dodge_time','dodge_cooldown','combo_timer','buffer_time','string_display','guard_break','block_stun','perfect_window','counter_window','notice_time'):
            setattr(self,field,max(0,getattr(self,field)-dt))
        for name in self.cooldowns: self.cooldowns[name]=max(0,self.cooldowns[name]-dt)
        if self.combo_timer==0: self.combo=0
        if not self.blocking and self.guard_break<=0:
            self.guard=min(100.0,self.guard+18*dt)
        if self.attack_name:
            self.attack_time+=dt*self.data.get("attack_speed",1.0); attack=ATTACKS[self.attack_name]
            if self.attack_time>=attack.startup+attack.active+attack.recovery:
                self.attack_name=None; self.string_length=0
        pressed=lambda key: bool(controls.get(key)) and not self.previous.get(key,False)
        for name in ('light_punch','heavy_punch','light_kick','heavy_kick','super'):
            if pressed(name):
                self.buffer_name='uppercut' if name=='heavy_punch' and controls.get('crouch') else name
                # Linked inputs can be pressed during startup or active frames.
                link = COMBO_LINKS.get((self.attack_name, self.buffer_name, self.string_length))
                self.buffer_time=.45 if link else .18
        if self.buffer_time>0 and self.buffer_name and self.block_stun<=0 and self.guard_break<=0:
            link = COMBO_LINKS.get((self.attack_name, self.buffer_name, self.string_length))
            current = ATTACKS.get(self.attack_name)
            # On contact (including guard), allow the next move after active
            # frames. Whiffs must finish their full recovery; strings cap at 3.
            if link and current and self.attack_connected and self.attack_time >= current.startup + current.active and self.hit_stun <= 0:
                self.attack_name = None
                if self.start_attack(self.buffer_name):
                    self.string_name, self.string_length = link
                    self.string_display = 1.2
                    self.buffer_name=None; self.buffer_time=0
            elif self.start_attack(self.buffer_name):
                self.string_length=1
                self.buffer_name=None; self.buffer_time=0
        can_act=self.hit_stun<=0 and self.guard_break<=0 and self.health>0
        # Holding away guards while free to act; the dedicated guard key remains.
        away = 'left' if self.facing == 1 else 'right'
        toward = 'right' if self.facing == 1 else 'left'
        back_guard = bool(controls.get(away)) and not controls.get(toward)
        guard_requested = bool(controls.get('block')) or back_guard or self.block_stun > 0
        self.blocking=guard_requested and can_act and not self.attack_name and self.on_ground
        if self.blocking and self.block_stun<=0 and pressed('block'):
            self.perfect_window=.12
        if self.block_stun > 0 and self.blocking:
            self.crouching=self.guard_low_locked
        else:
            self.crouching=bool(controls.get('crouch')) and self.on_ground and can_act and not self.attack_name
        direction=int(bool(controls.get('right')))-int(bool(controls.get('left')))
        if can_act:
            if pressed('special'):
                if self.ability_time>0:
                    self.notice='ABILITY ACTIVE'; self.notice_time=1.1
                elif self.ability_cooldown>0:
                    self.notice='ABILITY RECHARGING'; self.notice_time=1.1
                elif self.energy<30:
                    self.notice='NEED 30 ENERGY'; self.notice_time=1.1
                elif self.attack_name or self.block_stun>0:
                    self.notice='WAIT FOR RECOVERY'; self.notice_time=1.1
                else:
                    self.energy-=30; self.ability_time=5; self.ability_cooldown=12
                    self.notice=self.data.get('ability','SPECIAL').upper(); self.notice_time=1.5
                    if self.data.get('ability_type')=='evasion':
                        self.dodge_time=.30; self.vx=-self.facing*540
            if pressed('rage') and self.health<=self.data['health']*.25 and self.rage>=50 and self.rage_cooldown<=0:
                self.rage-=50; self.rage_time=6; self.rage_cooldown=15
            if pressed('dodge') and self.dodge_cooldown<=0 and not self.attack_name and self.block_stun<=0:
                self.dodge_time=.22; self.dodge_cooldown=1; self.vx=-self.facing*480
            if self.dodge_time<=0:
                speed=self.data['speed']*(1.25 if self.ability_time>0 and self.data.get('ability_type')=='surge' else 1)
                target=direction*speed*(.7 if back_guard else 1) if not (controls.get('block') or self.crouching or self.attack_name or self.block_stun>0) else 0
                self.vx+=max(-2400*dt,min(2400*dt,target-self.vx))
            if pressed('jump') and self.on_ground and not self.attack_name and not self.blocking and self.block_stun<=0:
                self.vy=-self.data['jump']; self.on_ground=False
        else: self.vx*=max(0,1-4*dt)
        self.walk_phase+=abs(self.vx)*dt/42; self.previous=dict(controls)
        return move(self,dt)
