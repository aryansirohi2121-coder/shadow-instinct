import os
import unittest
from unittest.mock import patch
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
from src.game import Game
from src.effects import Effects
from src.combat import ATTACKS

class CinematicEffectsTests(unittest.TestCase):
    def setUp(self):
        self.game=Game(); self.game.mode='local'; self.game.new_match()
        self.a,self.b=self.game.fighters
        self.a.x=300; self.b.x=390
    def tearDown(self):
        self.game.audio.stop_music()
        from src import ui
        ui._font.cache_clear(); pygame.quit()
    def test_real_hit_and_miss_generate_only_confirmed_impacts(self):
        self.a.start_attack('light_punch'); self.a.attack_time=ATTACKS['light_punch'].startup
        with patch.object(self.game,'read_controls',return_value={}): self.game.update(.001)
        self.assertEqual(self.game.effects.last_impact,'light_punch')
        self.assertLess(self.b.health,self.b.data['health'])
        self.game.new_round(); self.a,self.b=self.game.fighters
        self.a.x=200; self.b.x=900; self.a.start_attack('light_punch'); self.a.attack_time=ATTACKS['light_punch'].startup
        with patch.object(self.game,'read_controls',return_value={}): self.game.update(.001)
        self.assertIsNone(self.game.effects.last_impact)
    def test_defense_and_counter_select_distinct_visuals(self):
        fx=Effects()
        for result,expected in [({'blocked':True},'block'),({'blocked':True,'perfect':True},'perfect'),
                                ({'guard_broken':True},'guard_break'),({'counter':True},'counter')]:
            fx.contact(50,60,'heavy_punch',result,1,'MEDIUM',(100,20,20))
            self.assertEqual(fx.last_impact,expected)
    def test_strength_quality_caps_and_draw(self):
        fx=Effects(); light=fx.contact(50,60,'light_punch',{},1,'HIGH',(255,0,0)); n=len(fx.particles)
        heavy=fx.contact(50,60,'heavy_punch',{},1,'HIGH',(255,0,0))
        self.assertGreater(len(fx.particles)-n,n); self.assertGreater(heavy,light)
        for quality in ('LOW','MEDIUM','HIGH'):
            for _ in range(50): fx.contact(100,100,'super',{},1,quality,(200,50,60))
            self.assertLessEqual(len(fx.particles),fx.config['particle_limit'])
            surface=pygame.Surface((300,300)); fx.draw(surface); fx.update(.6)
            self.assertFalse(fx.particles)
    def test_hitstop_buffers_tap_and_does_not_repeat_hit(self):
        self.a.start_attack('heavy_punch'); self.a.attack_time=ATTACKS['heavy_punch'].startup
        with patch.object(self.game,'read_controls',return_value={}): self.game.update(.001)
        hp=self.b.health; self.assertGreater(self.game.hitstop,0)
        def controls(player): return {'light_punch':True} if player=='player1' else {}
        with patch.object(self.game,'read_controls',side_effect=controls): self.game.update(.01)
        with patch.object(self.game,'read_controls',return_value={}):
            self.game.update(.1)
        self.assertEqual(self.b.health,hp)
        self.assertEqual(self.a.buffer_name,'light_punch')
    def test_knockout_freeze_preserves_round_end(self):
        self.b.health=1; self.a.start_attack('heavy_punch'); self.a.attack_time=ATTACKS['heavy_punch'].startup
        with patch.object(self.game,'read_controls',return_value={}): self.game.update(.001)
        self.assertEqual(self.game.message,'K.O.'); self.assertGreater(self.game.hitstop,0)
        wins=self.game.wins[:]; remaining=self.game.round_end
        with patch.object(self.game,'read_controls',return_value={}): self.game.update(.01)
        self.assertEqual(self.game.wins,wins); self.assertEqual(self.game.round_end,remaining)

if __name__=='__main__': unittest.main()
