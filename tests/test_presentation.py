import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import unittest
import pygame
from src.game import Game
from src.settings import ROOT

class PresentationTests(unittest.TestCase):
    def setUp(self): self.game=Game()
    def tearDown(self): self.game.audio.stop_music(); pygame.quit()
    def key(self, key): self.game.event(pygame.event.Event(pygame.KEYDOWN,key=key))
    def test_menu_navigation_and_quality(self):
        g=self.game
        self.key(pygame.K_DOWN); self.assertEqual(g.selected,1)
        g.selected=6; old=g.quality; self.key(pygame.K_RETURN); self.assertNotEqual(g.quality,old)
        g.selected=0; self.key(pygame.K_RETURN); self.assertEqual(g.state,'setup')
        self.key(pygame.K_RETURN); self.assertEqual(g.state,'select')
    def test_background_assets_and_scaled_window(self):
        g=self.game
        for name in ('menu','underground','neon','temple','battlefield'):
            self.assertTrue((ROOT/'assets'/'backgrounds'/f'{name}_original.png').is_file())
        g.window=pygame.display.set_mode((900,600),pygame.RESIZABLE)
        g.draw(); self.assertEqual(g.window.get_size(),(900,600))
        g.state='arena_select'
        for index in range(len(g.arena_keys)):
            g.arena_index=index; g.draw()

if __name__=='__main__': unittest.main()
