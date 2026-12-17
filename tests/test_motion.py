import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import unittest
import pygame
from src.animation import animation_state
from src.combat import ATTACKS, resolve_hit
from src.fighter import Fighter
from src.physics import move
from src.settings import load_data, GROUND, ROOT
from src.sprite_assets import SpriteLibrary

class MotionTests(unittest.TestCase):
    def setUp(self):
        pygame.init(); pygame.display.set_mode((1,1))
        data=load_data('characters.json'); self.a=Fighter(data['demon'],300); self.b=Fighter(data['apex'],390)
    def tearDown(self): pygame.quit()
    def test_crouch_and_low_block_choose_crouching_art(self):
        self.a.update({'crouch':True},1/60)
        self.assertEqual(animation_state(self.a),'crouch'); self.assertEqual(self.a.hurtbox().height,105)
        self.a.update({'crouch':True,'block':True},1/60)
        self.assertEqual(animation_state(self.a),'crouch_block')
        library=SpriteLibrary(ROOT/'assets'/'characters'); library.load_character('demon'); library.load_character('apex')
        for key in ('demon','apex'):
            self.assertIsNotNone(library.get(key,'crouch'))
            self.assertIsNot(library.get(key,'crouch').frames[0],library.get(key,'idle').frames[0])
    def test_uppercut_launch_is_limited_and_resets_on_landing(self):
        self.a.start_attack('uppercut'); self.a.attack_time=ATTACKS['uppercut'].startup+.01
        self.assertIsNotNone(resolve_hit(self.a,self.b)); self.assertLess(self.b.vy,0)
        self.assertEqual(self.b.juggle_hits,1)
        for _ in range(120): move(self.b,1/60)
        self.assertEqual(self.b.y,GROUND); self.assertEqual(self.b.juggle_hits,0)
    def test_wall_bounce_is_bounded(self):
        self.b.x=1219; self.b.vx=400; self.b.hit_stun=.2
        move(self.b,.02); self.assertEqual(self.b.x,1220); self.assertLess(self.b.vx,0)
        self.assertTrue(self.b.wall_bounced)

if __name__=='__main__': unittest.main()
