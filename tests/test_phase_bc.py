import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import unittest
import pygame
from src.game import Game
from src.fighter import Fighter
from src.settings import load_data
from src.arena import draw_named_arena

class UpgradeTests(unittest.TestCase):
    def setUp(self): self.game=Game()
    def tearDown(self): pygame.quit()
    def test_arena_selection_starts_match_and_back(self):
        g=self.game; g.state='select'; g.selection_side=1
        g.event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN))
        self.assertEqual(g.state,'arena_select')
        g.event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RIGHT))
        self.assertEqual(g.arena_keys[g.arena_index],'neon')
        g.event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN))
        self.assertEqual(g.state,'fight')
    def test_all_arenas_draw_at_each_quality(self):
        surface=pygame.Surface((1280,720))
        for name in self.game.arena_keys:
            for quality in ('LOW','MEDIUM','HIGH'):
                draw_named_arena(surface,1.0,name,quality)
    def test_attack_speed_and_ability_are_character_specific(self):
        data=load_data('characters.json')
        fast=Fighter(data['rebel'],300); slow=Fighter(data['titan'],600)
        fast.start_attack('light_punch'); slow.start_attack('light_punch')
        fast.update({},.1); slow.update({},.1)
        self.assertGreater(fast.attack_time,slow.attack_time)
        assassin=Fighter(data['assassin'],300); assassin.energy=30
        assassin.update({'special':True},1/60)
        self.assertGreater(assassin.dodge_time,0)
        self.assertEqual(assassin.energy,0)
    def test_hitstop_does_not_advance_match_clock(self):
        g=self.game; g.new_match(); g.hitstop=.1; before=g.timer
        g.update(.05)
        self.assertEqual(g.timer,before)
        g.new_round(); self.assertEqual(g.hitstop,0)

if __name__=='__main__': unittest.main()
