import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import unittest
import pygame
from src.fighter import Fighter
from src.combat import resolve_hit
from src.settings import load_data
from src.effects import Effects

STEP=1/60
class ComboTests(unittest.TestCase):
    def setUp(self):
        data=load_data('characters.json'); self.a=Fighter(data['demon'],300); self.b=Fighter(data['apex'],380)
    def step(self, inputs=None, count=1, connect=True):
        for _ in range(count):
            self.a.update(inputs or {},STEP)
            if connect: resolve_hit(self.a,self.b)
    def test_twin_fang_three_button_sequence(self):
        self.step({'light_punch':True}); self.step(count=5)
        self.step({'light_punch':True}); self.step(count=7)
        self.assertEqual(self.a.string_length,2); self.assertEqual(self.a.attack_name,'light_punch')
        self.step({'heavy_punch':True}); self.step(count=11)
        self.assertEqual(self.a.string_name,'TWIN FANG FINISH'); self.assertEqual(self.a.string_length,3)
    def test_rising_fury_sequence(self):
        self.step({'light_punch':True}); self.step(count=5)
        self.step({'heavy_punch':True}); self.step(count=7)
        self.assertEqual(self.a.string_name,'RISING FURY')
        self.step(count=12)
        self.step({'heavy_kick':True}); self.step(count=8)
        self.assertEqual(self.a.string_name,'RISING FURY FINISH')

    def test_kick_string_and_block(self):
        self.b.blocking=True; self.b.crouching=True
        self.step({'light_kick':True}); self.step(count=7)
        self.step({'heavy_kick':True}); self.step(count=8)
        self.assertEqual(self.a.string_name,'SHADOW KICKS')
    def test_whiff_does_not_cancel_recovery(self):
        self.step({'light_punch':True},connect=False); self.step(count=5,connect=False)
        self.step({'heavy_punch':True},connect=False); self.step(count=6,connect=False)
        self.assertEqual(self.a.attack_name,'light_punch'); self.assertEqual(self.a.string_length,1)
    def test_effects_are_bounded_and_expire(self):
        effects=Effects()
        for _ in range(30): effects.impact(50,50,False,True)
        self.assertLessEqual(len(effects.rings),12)
        effects.update(.3); self.assertFalse(effects.rings)
        surface=pygame.Surface((200,200)); effects.draw_attack_trail(surface,self.a); effects.draw(surface)

if __name__=='__main__': unittest.main()
