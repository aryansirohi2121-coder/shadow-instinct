import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import unittest
import pygame
from src.fighter import Fighter
from src.combat import ATTACKS, resolve_hit
from src.settings import load_data
from src.game import Game

class CombatTests(unittest.TestCase):
    def setUp(self):
        data=load_data('characters.json')
        self.a=Fighter(data['demon'],300)
        self.b=Fighter(data['apex'],390)
    def test_attack_only_hits_during_active_frames_and_once(self):
        self.a.start_attack('light_punch')
        self.assertIsNone(resolve_hit(self.a,self.b))
        self.a.attack_time=ATTACKS['light_punch'].startup+.01
        self.assertIsNotNone(resolve_hit(self.a,self.b))
        health=self.b.health
        self.assertIsNone(resolve_hit(self.a,self.b))
        self.assertEqual(self.b.health,health)
    def test_out_of_range_and_recovery(self):
        self.a.start_attack('heavy_punch')
        self.a.attack_time=.2
        self.b.x=800
        self.assertIsNone(resolve_hit(self.a,self.b))
        self.assertFalse(self.a.start_attack('light_kick'))
    def test_block_reduces_damage_and_health_is_clamped(self):
        self.a.start_attack('heavy_punch'); self.a.attack_time=.2
        self.b.blocking=True
        hit=resolve_hit(self.a,self.b)
        self.assertTrue(hit['blocked']); self.assertLess(hit['damage'],85)
        self.b.health=1; self.a.attack_connected=False; self.b.blocking=False
        resolve_hit(self.a,self.b)
        self.assertEqual(self.b.health,0)

class RoundTests(unittest.TestCase):
    def setUp(self):
        self.game=Game(); self.game.new_match()
    def tearDown(self): pygame.quit()
    def test_knockout_and_best_of_three(self):
        g=self.game; g.fighters[1].health=0; g.finish_round()
        self.assertEqual(g.wins,[1,0]); self.assertEqual(g.message,'K.O.')
        g.update(3); g.fighters[1].health=0; g.finish_round(); g.update(3)
        self.assertEqual(g.state,'result'); self.assertEqual(g.wins,[2,0])
    def test_timeout_uses_health_percentage_and_draw_awards_no_win(self):
        g=self.game; g.timer=0; g.fighters[0].health=500; g.fighters[1].health=575
        g.finish_round(); self.assertEqual(g.wins,[0,0]); self.assertEqual(g.message,'DRAW')
        g.new_round(); g.fighters[0].health=900; g.fighters[1].health=575; g.finish_round()
        self.assertEqual(g.wins,[1,0]); self.assertEqual(g.message,'TIME UP')

if __name__=='__main__': unittest.main()

class AdvancedCombatTests(unittest.TestCase):
    def setUp(self):
        data=load_data('characters.json')
        self.a=Fighter(data['demon'],300); self.b=Fighter(data['apex'],390)
    def test_low_guard_and_energy(self):
        self.a.start_attack('light_kick'); self.a.attack_time=.11
        self.b.blocking=True; self.b.crouching=True
        hit=resolve_hit(self.a,self.b)
        self.assertTrue(hit['blocked']); self.assertGreater(self.a.energy,0)
    def test_super_cost_and_cooldown(self):
        self.assertFalse(self.a.start_attack('super'))
        self.a.energy=100; self.assertTrue(self.a.start_attack('super'))
        self.assertEqual(self.a.energy,35)
        self.a.attack_name=None; self.a.energy=100
        self.assertFalse(self.a.start_attack('super'))
    def test_rage_requires_low_health_and_meter(self):
        self.a.rage=100; self.a.update({'rage':True},1/60)
        self.assertEqual(self.a.rage_time,0)
        self.a.update({},1/60); self.a.health=200; self.a.update({'rage':True},1/60)
        self.assertGreater(self.a.rage_time,0); self.assertEqual(self.a.rage,50)
    def test_buffered_attack_starts_after_recovery(self):
        self.a.start_attack('light_punch')
        self.a.attack_time=.32
        self.a.update({'heavy_punch':True},.01)
        self.assertEqual(self.a.attack_name,'light_punch')
        self.a.update({},.05)
        self.assertEqual(self.a.attack_name,'heavy_punch')
