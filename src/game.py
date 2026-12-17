"""Application loop, input, menu, and best-of-three match rules."""
import random
import copy
import pygame
from .settings import WIDTH, HEIGHT, FPS, load_data
from .fighter import Fighter
from .combat import resolve_hit, attack_box
from .physics import separate
from .opponent_ai import OpponentAI
from .effects import Effects
from .arena import draw_named_arena
from .animation import draw_sprite_or_fighter
from .sprite_assets import SpriteLibrary
from .settings import ROOT
from .audio import Audio
from .input_devices import InputDevices
from .bindings import Bindings, ACTIONS, BUTTON_ACTIONS
from . import ui

class Game:
    def __init__(self):
        pygame.init()
        self.window=pygame.display.set_mode((WIDTH,HEIGHT),pygame.RESIZABLE)
        pygame.display.set_caption("SHADOW INSTINCT")
        self.canvas=pygame.Surface((WIDTH,HEIGHT))
        self.quality=load_data("graphics.json").get("quality", "MEDIUM").upper()
        if self.quality not in ("LOW", "MEDIUM", "HIGH"): self.quality="MEDIUM"
        self.clock=pygame.time.Clock(); self.audio=Audio()
        self.characters=load_data("characters.json")
        self.bindings=Bindings(ROOT / 'data'); self.controls=self.bindings.keyboard
        self.input_devices=InputDevices(self.controls, self.bindings.controller_defaults)
        self.input_devices.player_configs=self.bindings.controllers
        self.input_devices.restore_assignments(self.bindings.assignments)
        self.bind_player='player1'; self.bind_kind='keyboard'; self.bind_index=0
        self.bind_wait=False; self.bind_conflict=None; self.bind_message=''; self.controller_pause={}; self.bind_ignore_menu=None
        self.bind_snapshot=None; self.input_check=False
        self.setup_player=0; self.setup_return='select'; self.disconnect_message=''
        self.sprites=SpriteLibrary(ROOT / "assets" / "characters")
        for key, character in self.characters.items():
            character['_asset_key']=key
            self.sprites.load_character(key)
        self.state="menu"; self.selected=0; self.difficulty="Normal"; self.time=0; self.running=True
        self.effects=Effects(); self.mode="cpu"
        self.roster=list(self.characters); self.character_indices=[0,1]; self.selection_side=0
        self.training_damage=0; self.show_hitboxes=False; self.infinite_health=True
        self.arenas=load_data('arenas.json'); self.arena_keys=list(self.arenas); self.arena_index=0
        self.hitstop=0.0; self.flash=0.0
        self.freeze_inputs=[{},{}]; self.freeze_previous=None
    def new_match(self):
        self.wins=[0,0]; self.round_no=1; self.audio.start_music(); self.new_round()
    def new_round(self):
        self.fighters=[Fighter(self.characters[self.roster[self.character_indices[0]]],350),Fighter(self.characters[self.roster[self.character_indices[1]]],930)]
        self.ai=OpponentAI(self.difficulty); self.timer=60.0; self.round_end=0; self.message=""; self.effects=Effects(); self.hitstop=0; self.flash=0; self.freeze_inputs=[{},{}]; self.freeze_previous=None; self.state="fight"
    def finish_round(self):
        if self.round_end: return
        a,b=self.fighters
        # Compare remaining health percentages so different maximum health is fair.
        ratios=[a.health/a.data['health'], b.health/b.data['health']]
        winner=None if abs(ratios[0]-ratios[1])<1e-9 else int(ratios[1]>ratios[0])
        if winner is not None: self.wins[winner]+=1
        self.message="DRAW" if winner is None else ("K.O." if min(a.health,b.health)<=0 else "TIME UP")
        self.round_end=2.2
        if min(a.health,b.health)<=0:
            self.audio.play("ko")
            self.hitstop=max(self.hitstop,self.effects.config.get('knockout_hitstop',.12))
    def read_controls(self, player):
        return self.input_devices.actions(player)

    def binding_rows(self):
        return list(ACTIONS) if self.bind_kind=='keyboard' else ['character movement']+list(ACTIONS)+['horizontal axis','vertical axis','invert stick x','invert stick y','invert dpad x','invert dpad y','dead zone','check button input','restore previous settings','restore defaults','confirm and exit']

    def _try_binding(self, value, replace=False):
        action=self.binding_rows()[self.bind_index]
        try:
            conflict=self.bindings.bind(self.bind_kind,self.bind_player,action,value,replace)
            if conflict:
                self.bind_conflict=(value,conflict); self.bind_message='CONFLICT WITH '+conflict.upper()+' - ENTER REPLACE / ESC CANCEL'
            else:
                self.bind_message='SAVED'; self.bind_conflict=None
            self.bind_wait=False
        except OSError as exc:
            self.bind_wait=False; self.bind_message='SAVE FAILED: '+str(exc)

    def binding_event(self, key):
        if self.input_check:
            if key==pygame.K_ESCAPE: self.input_check=False; self.bind_message=''
            return
        if self.bind_conflict:
            if key in (pygame.K_RETURN,pygame.K_SPACE): self._try_binding(self.bind_conflict[0], True)
            elif key==pygame.K_ESCAPE: self.bind_conflict=None; self.bind_message='CANCELLED'
            return
        if self.bind_wait:
            if key==pygame.K_ESCAPE: self.bind_wait=False; self.bind_message='CANCELLED'
            elif self.bind_kind=='keyboard': self._try_binding(pygame.key.name(key))
            return
        rows=self.binding_rows()
        if key==pygame.K_ESCAPE: self.state='menu'
        elif key==pygame.K_TAB:
            self.bind_kind='controller' if self.bind_kind=='keyboard' else 'keyboard'; self.bind_index=0; self.bind_message=''
        elif key in (pygame.K_UP,pygame.K_w): self.bind_index=(self.bind_index-1)%len(rows)
        elif key in (pygame.K_DOWN,pygame.K_s): self.bind_index=(self.bind_index+1)%len(rows)
        elif key in (pygame.K_LEFT,pygame.K_RIGHT):
            row=rows[self.bind_index]; step=1 if key==pygame.K_RIGHT else -1
            cfg=self.bindings.controllers[self.bind_player]
            if self.bind_kind=='controller' and row in ('character movement','horizontal axis','vertical axis','invert stick x','invert stick y','invert dpad x','invert dpad y','dead zone'):
                device=self.input_devices.devices.get(self.input_devices.assignments[self.bind_player])
                if row=='character movement':
                    modes=['combined','dpad','stick','custom']
                    current=cfg.get('movement','combined' if cfg.get('dpad',True) else 'stick')
                    if not device: self.bind_message='ASSIGN A CONTROLLER FIRST'; return
                    for offset in range(1,len(modes)+1):
                        candidate=modes[(modes.index(current)+step*offset)%len(modes)]
                        if candidate in ('dpad','combined') and not device.get_numhats(): continue
                        if candidate in ('stick','combined') and device.get_numaxes()<2: continue
                        cfg['movement']=candidate; break
                elif row.endswith('axis'):
                    if not device or device.get_numaxes()==0: self.bind_message='NO CONTROLLER AXES AVAILABLE'; return
                    axis=row.split()[0]; cfg['axes'][axis]=(cfg['axes'][axis]+step)%device.get_numaxes()
                elif row.startswith('invert'):
                    group='hat' if 'dpad' in row else ''
                    name='invert_'+(group+'_' if group else '')+row[-1]
                    cfg[name]=not cfg.get(name,False)
                else: cfg['dead_zone']=round(max(.05,min(.95,cfg['dead_zone']+step*.05)),2)
                try: self.bindings.save('controller'); self.bind_message='SAVED'
                except OSError as exc: self.bind_message='SAVE FAILED: '+str(exc)
            else: self.bind_player='player2' if self.bind_player=='player1' else 'player1'
        elif key==pygame.K_r:
            try: self.bindings.reset(self.bind_kind,self.bind_player); self.bind_message='DEFAULTS RESTORED AND SAVED'
            except OSError as exc: self.bind_message='SAVE FAILED: '+str(exc)
        elif key in (pygame.K_RETURN,pygame.K_SPACE):
            row=rows[self.bind_index]
            if self.bind_kind=='controller' and row=='check button input':
                if self.input_devices.assignments[self.bind_player] is None: self.bind_message='ASSIGN A CONTROLLER FIRST'; return
                self.input_check=True; return
            if self.bind_kind=='controller' and row=='restore previous settings':
                if self.bind_snapshot is not None:
                    self.bindings.controllers[self.bind_player]=copy.deepcopy(self.bind_snapshot[self.bind_player])
                    try: self.bindings.save('controller'); self.bind_message='PREVIOUS SETTINGS RESTORED'
                    except OSError as exc: self.bind_message='SAVE FAILED: '+str(exc)
                return
            if self.bind_kind=='controller' and row=='restore defaults':
                try: self.bindings.reset('controller',self.bind_player); self.bind_message='DEFAULTS RESTORED'
                except OSError as exc: self.bind_message='SAVE FAILED: '+str(exc)
                return
            if self.bind_kind=='controller' and row=='confirm and exit': self.state='menu'; return
            if self.bind_kind=='controller' and row not in ACTIONS:
                self.bind_message='USE LEFT / RIGHT TO CHANGE'; return
            if self.bind_kind=='controller' and row in ACTIONS[:4] and self.bindings.controllers[self.bind_player].get('movement','combined')!='custom':
                self.bind_message='SET CHARACTER MOVEMENT TO CUSTOM FIRST'; return
            if self.bind_kind=='controller' and self.input_devices.assignments[self.bind_player] is None:
                self.bind_message='ASSIGN A CONTROLLER IN PLAYER SETUP FIRST'; return
            self.bind_wait=True; self.bind_message='PRESS A KEY (ESC CANCEL)' if self.bind_kind=='keyboard' else 'PRESS A CONTROLLER BUTTON (ESC CANCEL)'
    def event(self,e):
        if e.type==pygame.QUIT: self.running=False
        if e.type==pygame.JOYDEVICEADDED:
            self.input_devices.add(e.device_index); return
        if e.type==pygame.JOYDEVICEREMOVED:
            affected=self.input_devices.remove(e.instance_id)
            if affected:
                self.bind_wait=False; self.bind_conflict=None; self.input_check=False
                self.disconnect_message=', '.join(p.upper().replace('PLAYER','P') for p in affected) + ' CONTROLLER DISCONNECTED - KEYBOARD ACTIVE'
                if self.state=='fight': self.state='pause'
            return
        if self.state=='controls' and self.bind_wait and e.type==pygame.JOYBUTTONDOWN:
            if self.bind_kind=='controller' and e.instance_id==self.input_devices.assignments[self.bind_player]:
                self.bind_ignore_menu=e.instance_id; self._try_binding(e.button)
            return
        if e.type!=pygame.KEYDOWN: return
        if self.state=='controls':
            self.binding_event(e.key); return
        if self.state in ("menu", "select", "arena_select"): self.audio.play("menu")
        if self.state=="menu":
            if e.key in (pygame.K_UP,pygame.K_w): self.selected=(self.selected-1)%8
            elif e.key in (pygame.K_DOWN,pygame.K_s): self.selected=(self.selected+1)%8
            elif e.key in (pygame.K_RETURN,pygame.K_SPACE):
                if self.selected<3:
                    self.mode=["cpu","local","training"][self.selected]; self.selection_side=0; self.setup_player=0; self.setup_return='select'; self.state="setup"
                elif self.selected==3:
                    levels=["Easy","Normal","Hard"]; self.difficulty=levels[(levels.index(self.difficulty)+1)%3]
                elif self.selected==4: self.state="controls"; self.bind_message=''; self.bind_wait=False; self.bind_conflict=None; self.bind_snapshot=copy.deepcopy(self.bindings.controllers)
                elif self.selected==5: self.state="story_info"
                elif self.selected==6:
                    qualities=['LOW','MEDIUM','HIGH']; self.quality=qualities[(qualities.index(self.quality)+1)%3]
                else: self.running=False
        elif self.state=="setup":
            if getattr(e, 'repeat', False): return
            if e.key in (pygame.K_UP,pygame.K_w,pygame.K_DOWN,pygame.K_s): self.setup_player=1-self.setup_player
            elif e.key in (pygame.K_LEFT,pygame.K_a): self.input_devices.cycle('player'+str(self.setup_player+1),-1)
            elif e.key in (pygame.K_RIGHT,pygame.K_d): self.input_devices.cycle('player'+str(self.setup_player+1),1)
            elif e.key==pygame.K_ESCAPE: self.state='pause' if self.setup_return=='pause' else 'menu'
            elif e.key in (pygame.K_RETURN,pygame.K_SPACE):
                preferences=self.input_devices.assignment_preferences()
                previous_preferences=self.bindings.assignments
                try:
                    old={k:v for k,v in self.bindings.assignments.items() if v is not None}
                    new={k:v for k,v in preferences.items() if v is not None}
                    if old!=new:
                        self.bindings.assignments=preferences; self.bindings.save('controller')
                    self.state=self.setup_return; self.disconnect_message=''
                except OSError as exc:
                    self.bindings.assignments=previous_preferences
                    self.disconnect_message='COULD NOT SAVE DEVICE SETUP: '+str(exc)
        elif self.state=="select":
            if e.key in (pygame.K_LEFT,pygame.K_a): self.character_indices[self.selection_side]=(self.character_indices[self.selection_side]-1)%len(self.roster)
            elif e.key in (pygame.K_RIGHT,pygame.K_d): self.character_indices[self.selection_side]=(self.character_indices[self.selection_side]+1)%len(self.roster)
            elif e.key==pygame.K_ESCAPE: self.state="menu"
            elif e.key in (pygame.K_RETURN,pygame.K_SPACE):
                if self.selection_side==0: self.selection_side=1
                else: self.state="arena_select"
        elif self.state=="arena_select":
            if e.key in (pygame.K_LEFT,pygame.K_a): self.arena_index=(self.arena_index-1)%len(self.arena_keys)
            elif e.key in (pygame.K_RIGHT,pygame.K_d): self.arena_index=(self.arena_index+1)%len(self.arena_keys)
            elif e.key==pygame.K_ESCAPE: self.state="select"; self.selection_side=1
            elif e.key in (pygame.K_RETURN,pygame.K_SPACE): self.training_damage=0; self.new_match()
        elif self.state=="story_info":
            if e.key in (pygame.K_ESCAPE,pygame.K_RETURN): self.state="menu"
        elif self.state=="fight":
            pause_keys={pygame.K_ESCAPE}
            for player in ('player1','player2'):
                if self.input_devices.assignments[player] is None:
                    try: pause_keys.add(pygame.key.key_code(self.controls[player].get('pause','escape')))
                    except (ValueError, TypeError): pass
            if e.key in pause_keys: self.state="pause"
            elif self.mode=="training" and e.key==pygame.K_F1: self.show_hitboxes=not self.show_hitboxes
            elif self.mode=="training" and e.key==pygame.K_F2: self.infinite_health=not self.infinite_health
        elif self.state=="pause":
            if e.key==pygame.K_ESCAPE: self.state="fight"
            elif e.key==pygame.K_m: self.state="menu"; self.audio.stop_music()
            elif e.key in (pygame.K_s,pygame.K_DOWN): self.setup_player=0; self.setup_return='pause'; self.state='setup'
        elif self.state=="result":
            if e.key==pygame.K_RETURN: self.new_match()
            elif e.key==pygame.K_ESCAPE: self.state="menu"; self.audio.stop_music()
    def update(self,dt):
        self.time+=dt
        if self.state!="fight": return
        self.effects.update(dt)
        self.flash=max(0,self.flash-dt)
        if self.hitstop>0:
            # Preserve new combat button edges during the freeze, including
            # taps released before simulation resumes. Movement stays live.
            if self.freeze_previous is None: self.freeze_previous=[dict(f.previous) for f in self.fighters]
            for i in range(2):
                if i==1 and self.mode!='local': continue
                now=self.read_controls('player'+str(i+1))
                for action in ('light_punch','heavy_punch','light_kick','heavy_kick','super','special','rage','dodge'):
                    if now.get(action) and not self.freeze_previous[i].get(action): self.freeze_inputs[i][action]=True
                self.freeze_previous[i]=now
            frozen=min(dt,self.hitstop)
            self.hitstop=max(0,self.hitstop-frozen)
            dt-=frozen
            if dt<=1e-9: return
        if self.round_end:
            self.round_end-=dt
            if self.round_end<=0:
                if max(self.wins)>=2: self.state="result"
                else: self.round_no+=1; self.new_round()
            return
        if self.mode!='training': self.timer=max(0,self.timer-dt)
        a,b=self.fighters
        a.facing=1 if b.x>=a.x else -1; b.facing=-a.facing
        inputs=[self.read_controls('player1'), self.ai.update(b,a,dt) if self.mode=='cpu' else ({} if self.mode=='training' else self.read_controls('player2'))]
        for i in range(2):
            for action in self.freeze_inputs[i]: self.fighters[i].previous[action]=False
            inputs[i].update(self.freeze_inputs[i])
        self.freeze_inputs=[{},{}]; self.freeze_previous=None
        for f,control in zip(self.fighters,inputs):
            previous_ability=f.ability_time
            previous_wall=f.wall_bounced
            landed=f.update(control,dt)
            if previous_ability<=0 and f.ability_time>0:
                self.audio.play('special')
                self.effects.burst(f.x,f.y-100,tuple(f.data['color']),{'LOW':4,'MEDIUM':9,'HIGH':16}[self.quality],upward=True)
            if landed: self.effects.ground_impact(f.x,f.y,self.quality)
            if f.wall_bounced and not previous_wall: self.effects.ground_impact(f.x,f.y-85,self.quality,1 if f.x<640 else -1)
        separate(a,b)
        # Collect both hits before finishing the round, allowing simultaneous knockouts.
        for attacker,defender in ((a,b),(b,a)):
            hit=resolve_hit(attacker,defender)
            if hit:
                if self.mode=='training': self.training_damage+=hit['damage']
                box=attack_box(attacker)
                contact=box.clip(defender.hurtbox()).center if box else (hit['x'],hit['y'])
                duration=self.effects.contact(*contact,attacker.attack_name,hit,attacker.facing,self.quality,attacker.data['color'])
                self.hitstop=max(self.hitstop,duration)
                self.audio.play('guard_break' if hit['guard_broken'] else 'perfect' if hit['perfect'] else 'block' if hit['blocked'] else ('super' if attacker.attack_name=='super' else ('kick' if 'kick' in attacker.attack_name else 'punch')))
        if self.mode=='training' and self.infinite_health:
            a.health=a.data['health']; b.health=b.data['health']
        elif a.health<=0 or b.health<=0 or self.timer<=0: self.finish_round()
    def draw(self):
        s=self.canvas
        if self.state=='menu':
            ui.menu(s,self.selected,self.time,self.difficulty,self.quality)
        elif self.state=='setup':
            s.fill((12,15,22)); ui.text(s,'PLAYER DEVICE SETUP',45,ui.WHITE,640,65,True,True)
            for side in range(2):
                player='player'+str(side+1); y=180+side*125
                color=ui.GOLD if side==self.setup_player else ui.WHITE
                ui.text(s,('> ' if side==self.setup_player else '')+'PLAYER '+str(side+1),25,color,120,y,bold=True)
                ui.text(s,'<  '+self.input_devices.label(player)+'  >',24,color,530,y,bold=True)
                if self.input_devices.assignments[player] is None:
                    keys=self.controls[player]
                    guide='MOVE: '+str(keys.get('left') or '-')+' / '+str(keys.get('right') or '-')+'   PUNCH: '+str(keys.get('light_punch') or '-')+' / '+str(keys.get('heavy_punch') or '-')
                    extra='GUARD: '+str(keys.get('block') or '-')+'   DODGE: '+str(keys.get('dodge') or '-')+'   SUPER: '+str(keys.get('super') or '-')
                else:
                    buttons=self.bindings.controllers[player]['buttons']
                    guide='STICK / D-PAD MOVE   |   PUNCH: '+str(buttons.get('light_punch'))+' / '+str(buttons.get('heavy_punch'))
                    extra='GUARD: '+str(buttons.get('block'))+'   DODGE: '+str(buttons.get('dodge'))+'   SUPER: '+str(buttons.get('super'))
                ui.text(s,guide,17,ui.MUTED,530,y+40)
                ui.text(s,extra,16,ui.MUTED,530,y+65)
            ui.text(s,'UP / DOWN PLAYER    LEFT / RIGHT DEVICE',21,ui.WHITE,640,500,True)
            ui.text(s,'ENTER / CONTROLLER CONFIRM    ESC BACK',19,ui.GOLD,640,550,True)
            ui.text(s,'REMAP IN MAIN MENU: CONTROLS / KEYBINDINGS',16,ui.MUTED,640,610,True)
            if self.disconnect_message: ui.text(s,self.disconnect_message,17,ui.RED,640,660,True)
        elif self.state=='select':
            s.fill((12,15,22)); ui.text(s,"SELECT FIGHTERS",48,ui.WHITE,640,70,True,True)
            ui.text(s,"PLAYER 1" if self.selection_side==0 else ("OPPONENT" if self.mode!='local' else "PLAYER 2"),21,ui.GOLD,640,125,True,True)
            for side,x in enumerate((350,930)):
                fighter=Fighter(self.characters[self.roster[self.character_indices[side]]],x); fighter.y=440; fighter.facing=1 if side==0 else -1
                draw_sprite_or_fighter(s,fighter,self.time,self.sprites)
                ui.text(s,fighter.data['name'],25,ui.WHITE,x,485,True,True)
                ui.text(s,fighter.data['style'],16,ui.GOLD,x,520,True)
                ui.text(s,fighter.data['ability'].upper(),15,ui.MUTED,x,572,True)
                ui.text(s,"HP %s  SPEED %s"%(fighter.data['health'],fighter.data['speed']),16,ui.MUTED,x,548,True)
                if side==self.selection_side: ui.text(s,"<     SELECT     >",20,ui.RED,x,610,True,True)
            ui.text(s,"LEFT / RIGHT CHOOSE     ENTER CONFIRM     ESC BACK",18,ui.WHITE,640,665,True)
        elif self.state=='arena_select':
            draw_named_arena(s,self.time,self.arena_keys[self.arena_index],self.quality)
            shade=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA)
            pygame.draw.rect(shade,(5,8,14,185),(0,0,WIDTH,105))
            pygame.draw.rect(shade,(5,8,14,200),(0,HEIGHT-145,WIDTH,145))
            s.blit(shade,(0,0))
            ui.text(s,"SELECT ARENA",42,ui.WHITE,640,48,True,True)
            ui.text(s,"<  " + self.arenas[self.arena_keys[self.arena_index]]['name'] + "  >",32,ui.GOLD,640,610,True,True)
            ui.text(s,"LEFT / RIGHT CHOOSE     ENTER FIGHT     ESC BACK",18,ui.WHITE,640,665,True)
        elif self.state=='story_info':
            s.fill((12,15,22)); ui.text(s,"STORY ADVENTURE",52,ui.WHITE,100,100,bold=True)
            ui.text(s,"COMING SOON",30,ui.GOLD,100,200,bold=True)
            ui.text(s,"Tournament chapters, dialogue and progression are in development.",22,ui.MUTED,100,260)
            ui.text(s,"ENTER / ESC BACK",20,ui.WHITE,100,630)
        elif self.state=='controls':
            s.fill((12,15,22)); ui.text(s,'CONTROLS / KEYBINDINGS',38,ui.WHITE,640,45,True,True)
            ui.text(s,self.bind_player.upper()+'   /   '+self.bind_kind.upper()+'   /   '+self.input_devices.label(self.bind_player),20,ui.GOLD,640,90,True)
            rows=self.binding_rows(); start=max(0,min(self.bind_index-5,len(rows)-10))
            cfg=self.bindings.controllers[self.bind_player]
            for n,row in enumerate(rows[start:start+10]):
                index=start+n; color=ui.GOLD if index==self.bind_index else ui.WHITE
                if self.bind_kind=='keyboard':
                    val=self.controls[self.bind_player].get(row); alt=self.controls.get(self.bind_player+'_alternative',{}).get(row)
                    value=str(val or 'UNBOUND') + (' / '+alt if alt else '')
                elif row in ACTIONS:
                    button=(cfg.get('movement_buttons',{}) if row in ACTIONS[:4] else cfg['buttons']).get(row)
                    value='BUTTON '+str(button) if button is not None else 'UNBOUND'
                elif row=='character movement': value=cfg.get('movement','combined' if cfg.get('dpad',True) else 'stick')
                elif row.endswith('axis'): value=str(cfg['axes'][row.split()[0]])
                elif row.startswith('invert'):
                    name='invert_'+('hat_' if 'dpad' in row else '')+row[-1]
                    value='ON' if cfg.get(name,False) else 'OFF'
                elif row=='dead zone': value=str(cfg['dead_zone'])
                else: value='ENTER'
                if self.bind_kind=='controller' and row in ACTIONS[:4] and cfg.get('movement','combined')!='custom': value=cfg.get('movement','combined').upper()
                if index==self.bind_index: pygame.draw.rect(s,(95,28,43),(185,130+n*42,900,35),border_radius=5); pygame.draw.rect(s,ui.BLUE,(185,130+n*42,5,35))
                ui.text(s,('> ' if index==self.bind_index else '  ')+row.replace('_',' ').upper(),21,color,220,135+n*42,bold=index==self.bind_index)
                ui.text(s,value.upper(),21,color,760,135+n*42)
            ui.text(s,'UP/DOWN ACTION   LEFT/RIGHT PLAYER OR SETTING   TAB DEVICE   R RESET',17,ui.WHITE,640,585,True)
            ui.text(s,'ENTER CHANGE   ESC BACK/CANCEL   PAD: 0 CONFIRM  1 BACK  2 DEVICE  3 RESET',16,ui.MUTED,640,620,True)
            if self.bind_message: ui.text(s,self.bind_message,19,ui.GOLD,640,665,True,True)
            if self.input_check:
                overlay=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); overlay.fill((5,8,18,235)); s.blit(overlay,(0,0))
                ui.text(s,'CHECK BUTTON INPUT',38,ui.WHITE,640,130,True,True)
                ident=self.input_devices.assignments[self.bind_player]; device=self.input_devices.devices.get(ident)
                if device:
                    try:
                        axes=', '.join(f'{i}: {device.get_axis(i):+.2f}' for i in range(device.get_numaxes())) or 'none'
                        hats=', '.join(str(device.get_hat(i)) for i in range(device.get_numhats())) or 'none'
                        buttons=', '.join(str(i) for i in range(device.get_numbuttons()) if device.get_button(i)) or 'none'
                        for i,line in enumerate(('AXES: '+axes,'HATS: '+hats,'PRESSED BUTTONS: '+buttons)):
                            ui.text(s,line,21,ui.BLUE,100,245+i*65)
                    except pygame.error: ui.text(s,'CONTROLLER DISCONNECTED',24,ui.RED,640,350,True)
                ui.text(s,'BACK / ESC TO RETURN',20,ui.WHITE,640,600,True)
        else:
            draw_named_arena(s,self.time,self.arena_keys[self.arena_index],self.quality)
            for f in sorted(self.fighters,key=lambda f:f.y): draw_sprite_or_fighter(s,f,self.time,self.sprites)
            if self.quality != 'LOW':
                for fighter in self.fighters: self.effects.draw_attack_trail(s,fighter)
            self.effects.draw(s)
            if self.flash>0 and self.quality!='LOW':
                flash=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); flash.fill((255,232,207,35)); s.blit(flash,(0,0))
            ui.hud(s,self.fighters,self.timer,self.wins,self.round_no)
            for i,f in enumerate(self.fighters):
                x=55 if i==0 else 745
                pygame.draw.rect(s,(30,40,50),(x,128,200,9)); pygame.draw.rect(s,ui.BLUE,(x,128,int(2*f.energy),9))
                pygame.draw.line(s,ui.WHITE,(x+60,126),(x+60,139),1) # 30 energy: ability threshold
                pygame.draw.rect(s,(50,30,30),(x,141,200,7)); pygame.draw.rect(s,ui.RED,(x,141,int(2*f.rage),7))
                pygame.draw.rect(s,(45,44,36),(x,152,200,6)); pygame.draw.rect(s,ui.GOLD,(x,152,int(2*f.guard),6))
                if f.notice_time>0: ui.text(s,f.notice,16,ui.GOLD,x,213,bold=True)
                elif f.ability_time>0: ui.text(s,'ACTIVE %.1f'%f.ability_time,14,ui.BLUE,x,213,bold=True)
                elif f.ability_cooldown>0: ui.text(s,'RECHARGE %.1f'%f.ability_cooldown,14,ui.MUTED,x,213,bold=True)
                elif f.energy>=30: ui.text(s,'SPECIAL READY',14,ui.GOLD,x,213,bold=True)
                if f.combo>1: ui.text(s,str(f.combo)+" HIT COMBO",20,ui.GOLD,x,169,bold=True)
                if f.string_display>0: ui.text(s,f.string_name,16,ui.WHITE,x,185,bold=True)
                if f.rage_time>0 or f.ability_time>0:
                    pygame.draw.circle(s,ui.RED if f.rage_time>0 else ui.BLUE,(int(f.x),int(f.y-100)),75,3)
                if f.blocking:
                    color=ui.GOLD if f.perfect_window>0 else ui.BLUE
                    pygame.draw.arc(s,color,(int(f.x)-54,int(f.y)-175,108,150),-1.1,1.1,3)
                if self.show_hitboxes and self.mode=='training':
                    from .combat import attack_box
                    pygame.draw.rect(s,ui.BLUE,f.hurtbox(),2); box=attack_box(f)
                    if box: pygame.draw.rect(s,ui.RED,box,2)
            if self.mode=='training':
                ui.text(s,"TRAINING  DAMAGE: "+str(self.training_damage),20,ui.GOLD,640,180,True,True)
                ui.text(s,"F1 HITBOXES  F2 INFINITE HEALTH: "+("ON" if self.infinite_health else "OFF"),16,ui.WHITE,640,210,True)
                ui.text(s,"P1 STRINGS: J J K  /  J K I  /  U I",16,ui.WHITE,640,238,True)
            if self.round_end: ui.text(s,self.message,80,ui.WHITE,640,300,center=True,bold=True)
            if self.state in ('pause','result'):
                overlay=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); overlay.fill((3,5,10,185)); s.blit(overlay,(0,0))
                if self.state=='pause':
                    ui.text(s,"PAUSED",65,ui.WHITE,640,280,True,True); ui.text(s,"ESC RESUME     DOWN DEVICE SETUP     M MAIN MENU",20,ui.GOLD,640,365,True)
                    if self.disconnect_message: ui.text(s,self.disconnect_message,20,ui.WHITE,640,425,True,True)
                else:
                    winner=0 if self.wins[0]>self.wins[1] else 1
                    ui.text(s,"VICTORY",68,ui.GOLD,640,240,True,True)
                    ui.text(s,self.fighters[winner].data['name'],38,ui.WHITE,640,325,True,True)
                    ui.text(s,"ENTER REMATCH     ESC MAIN MENU",22,ui.WHITE,640,405,True)
        size=self.window.get_size(); scale=min(size[0]/WIDTH,size[1]/HEIGHT)
        target=(max(1,int(WIDTH*scale)),max(1,int(HEIGHT*scale)))
        # A single filtered resample avoids the old blocky intermediate enlargement.
        scaled=pygame.transform.smoothscale(s,target)
        self.window.fill((0,0,0)); ox=(size[0]-scaled.get_width())//2; oy=(size[1]-scaled.get_height())//2
        shake=int(self.effects.shake) if self.state=='fight' else 0
        self.window.blit(scaled,(ox+random.randint(-shake,shake),oy+random.randint(-shake,shake)))
        pygame.display.flip()
    def run(self):
        accumulator=0.0; step=1/FPS
        while self.running:
            accumulator+=min(self.clock.tick(FPS)/1000,.1)
            for event in pygame.event.get(): self.event(event)
            self.poll_controller_menu()
            while accumulator>=step:
                self.update(step); accumulator-=step
            self.draw()
        pygame.quit()

    def poll_controller_menu(self):
        """Turn controller edges into the same commands used by the menus."""
        mapping={'left':pygame.K_LEFT, 'right':pygame.K_RIGHT, 'up':pygame.K_UP,
                 'down':pygame.K_DOWN, 'confirm':pygame.K_RETURN,
                 'back':pygame.K_ESCAPE, 'pause':pygame.K_ESCAPE,
                 'tab':pygame.K_TAB, 'reset':pygame.K_r}
        setup_player='player'+str(self.setup_player+1) if self.state=='setup' else None
        presses=self.input_devices.menu_presses(setup_player)
        paused_now=False
        if self.state=='fight':
            for player,ident in self.input_devices.assignments.items():
                held=bool(ident is not None and self.input_devices.actions(player).get('pause'))
                if held and not self.controller_pause.get(player,False): self.state='pause'; paused_now=True
                self.controller_pause[player]=held
        else:
            for player,ident in self.input_devices.assignments.items():
                self.controller_pause[player]=bool(ident is not None and self.input_devices.actions(player).get('pause'))
        for ident, action in presses:
            if paused_now: continue
            if ident==self.bind_ignore_menu: continue
            if self.state=='controls' and (self.bind_wait or self.bind_conflict and action not in ('confirm','back')): continue
            if self.state=='fight':
                continue
            if self.state=='pause' and action=='pause' and self.controller_pause.get(next((p for p,v in self.input_devices.assignments.items() if v==ident),''),False): continue
            if self.state=='pause' and action=='confirm':
                key=pygame.K_m
            else:
                key=mapping.get(action)
            if key is not None: self.event(pygame.event.Event(pygame.KEYDOWN,key=key))
        self.bind_ignore_menu=None
