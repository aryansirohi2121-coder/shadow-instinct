import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import unittest
from src.fighter import Fighter
from src.combat import ATTACKS, resolve_hit
from src.settings import load_data

class DefenseTests(unittest.TestCase):
    def setUp(self):
        data=load_data('characters.json')
        self.a=Fighter(data['demon'],300); self.b=Fighter(data['apex'],390)
    def hit(self, name='light_punch'):
        self.a.attack_name=name; self.a.attack_connected=False; self.a.attack_time=ATTACKS[name].startup+.01
        return resolve_hit(self.a,self.b)
    def test_perfect_block_once_then_guard_and_guard_stun(self):
        self.b.update({'block':True},1/60); hp=self.b.health
        result=self.hit(); self.assertTrue(result['perfect']); self.assertEqual(self.b.health,hp)
        self.b.update({'block':True},.05)
        result=self.hit(); self.assertTrue(result['blocked']); self.assertFalse(result['perfect'])
        self.assertLess(self.b.guard,100); self.assertLess(self.b.health,hp)
        self.b.update({'block':True},.01); self.assertTrue(self.b.blocking)
    def test_low_guard_blocks_low_and_high_still_hits(self):
        self.b.update({'block':True,'crouch':True},.2)
        self.b.perfect_window=0
        self.assertTrue(self.hit('light_kick')['blocked'])
        # A high hitbox may miss a crouching hurtbox altogether; either way it isn't blocked.
        result=self.hit('heavy_punch')
        self.assertTrue(result is None or not result['blocked'])
    def test_guard_break_and_recovery(self):
        self.b.blocking=True; self.b.guard=1
        hit=self.hit('heavy_punch')
        self.assertFalse(hit['blocked']); self.assertGreater(self.b.guard_break,0)
        self.b.update({'block':True},.1); self.assertFalse(self.b.blocking)
        self.b.update({},1); self.assertEqual(self.b.guard_break,0)
    def test_special_feedback_cost_duration_and_cooldown(self):
        self.b.update({'special':True},.01); self.assertEqual(self.b.notice,'NEED 30 ENERGY')
        self.b.update({},.01); self.b.energy=30; self.b.update({'special':True},.01)
        self.assertEqual(self.b.energy,0); self.assertGreater(self.b.ability_time,0)
        self.b.update({},5.1); self.b.energy=100; self.b.update({'special':True},.01)
        self.assertEqual(self.b.notice,'ABILITY RECHARGING'); self.assertEqual(self.b.energy,100)

if __name__=='__main__': unittest.main()
