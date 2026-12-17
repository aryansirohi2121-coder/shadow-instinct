import json
import os
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
from src.bindings import Bindings
from src.game import Game
from src.settings import ROOT

class BindingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)
        for name in ('controls_defaults.json','controllers_defaults.json','controls.json','controllers.json'):
            (self.path/name).write_text((ROOT/'data'/name).read_text())
        self.b=Bindings(self.path)
    def tearDown(self): self.tmp.cleanup()
    def test_keyboard_conflict_cancel_replace_and_reset_persist(self):
        old=(self.path/'controls.json').read_text()
        self.assertEqual(self.b.bind('keyboard','player1','left','d'),'right')
        self.assertEqual((self.path/'controls.json').read_text(),old)
        self.b.bind('keyboard','player1','left','d',True)
        b=Bindings(self.path)
        self.assertEqual(b.keyboard['player1']['left'],'d')
        self.assertIsNone(b.keyboard['player1']['right'])
        b.reset('keyboard','player1')
        self.assertEqual(Bindings(self.path).keyboard['player1']['right'],'d')
    def test_controller_per_player_and_reset(self):
        self.b.bind('controller','player1','light_punch',12)
        b=Bindings(self.path)
        self.assertEqual(b.controllers['player1']['buttons']['light_punch'],12)
        self.assertEqual(b.controllers['player2']['buttons']['light_punch'],0)
        b.reset('controller','player1')
        self.assertEqual(Bindings(self.path).controllers['player1']['buttons']['light_punch'],0)
    def test_invalid_and_incomplete_settings_are_not_overwritten(self):
        (self.path/'controls.json').write_text('{broken')
        (self.path/'controllers.json').write_text(json.dumps({'dead_zone':'bad','buttons':{'block':-4}}))
        b=Bindings(self.path)
        self.assertEqual(b.keyboard['player1']['left'],'a')
        self.assertEqual(b.controllers['player1']['buttons']['block'],4)
        self.assertEqual((self.path/'controls.json').read_text(),'{broken')
    def test_editor_cancel_and_missing_controller(self):
        g=Game()
        try:
            g.state='controls'; g.binding_event(pygame.K_RETURN)
            self.assertTrue(g.bind_wait)
            g.binding_event(pygame.K_ESCAPE)
            self.assertFalse(g.bind_wait); self.assertEqual(g.bind_message,'CANCELLED')
            g.binding_event(pygame.K_TAB); g.bind_index=5; g.binding_event(pygame.K_RETURN)
            self.assertIn('ASSIGN A CONTROLLER',g.bind_message)
            g.draw()
        finally:
            from src import ui
            ui._font.cache_clear()
            pygame.quit()

if __name__=='__main__': unittest.main()
