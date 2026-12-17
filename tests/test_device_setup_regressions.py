import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame
from src.bindings import Bindings
from src.game import Game
from test_input_devices import FakeController, Keys


class SetupRegressionTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.game.state = 'setup'
        self.game.input_devices.assignments = {'player1': None, 'player2': None}
        self.a, self.b = FakeController('A'), FakeController('B')
        self.game.input_devices.devices = {10: self.a, 11: self.b}

    def tearDown(self):
        self.game.audio.stop_music()
        pygame.quit()

    def key(self, key, **kw):
        self.game.event(pygame.event.Event(pygame.KEYDOWN, key=key, **kw))

    def test_keyboard_both_players_duplicates_and_confirmation(self):
        self.key(pygame.K_RIGHT)
        self.assertEqual(self.game.input_devices.assignments['player1'], 10)
        self.key(pygame.K_DOWN)
        self.key(pygame.K_RIGHT)
        self.assertEqual(self.game.input_devices.assignments['player2'], 11)
        self.key(pygame.K_RIGHT, repeat=True)
        self.assertEqual(self.game.input_devices.assignments['player2'], 11)
        with patch.object(self.game.bindings, 'save'):
            self.key(pygame.K_RETURN)
        self.assertEqual(self.game.state, 'select')
        self.assertFalse(self.game.input_devices.assign('player2', 10))

    def test_dpad_and_configured_stick_edges(self):
        cfg = self.game.bindings.controllers['player1']
        cfg['axes'] = {'horizontal': 2, 'vertical': 1}
        cfg['dead_zone'] = .6
        cfg['invert_x'] = True
        self.a.axes = [0., 0., .5]
        self.game.poll_controller_menu()
        self.assertIsNone(self.game.input_devices.assignments['player1'])
        self.a.axes[2] = .8
        self.game.poll_controller_menu()
        self.assertEqual(self.game.input_devices.assignments['player1'], 10)
        for _ in range(10): self.game.poll_controller_menu()
        self.assertEqual(self.game.input_devices.assignments['player1'], 10)
        self.a.axes[2] = 0
        self.game.poll_controller_menu()
        self.a.hat = (-1, 0)
        self.game.poll_controller_menu()
        self.assertIsNone(self.game.input_devices.assignments['player1'])
        self.assertEqual(self.game.setup_player, 0)

    def test_disconnect_reassign_and_combat(self):
        self.game.input_devices.assign('player1', 10)
        self.game.mode = 'local'
        self.game.new_match()
        self.game.event(pygame.event.Event(pygame.JOYDEVICEREMOVED, instance_id=10))
        self.assertEqual(self.game.state, 'pause')
        self.key(pygame.K_DOWN)
        self.key(pygame.K_RIGHT)
        self.assertEqual(self.game.input_devices.assignments['player1'], 11)
        self.b.buttons[0] = True
        self.b.buttons[4] = True
        actions = self.game.input_devices.actions('player1')
        self.assertTrue(actions['light_punch'])
        self.assertTrue(actions['block'])
        with patch.object(self.game.bindings, 'save'):
            self.key(pygame.K_RETURN)
        self.key(pygame.K_ESCAPE)
        self.assertEqual(self.game.state, 'fight')

    def test_keyboard_back(self):
        self.key(pygame.K_ESCAPE)
        self.assertEqual(self.game.state, 'menu')


class InvalidSettingsTests(unittest.TestCase):
    def test_missing_defaults_and_invalid_files_are_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path / 'controllers.json').write_text('{broken')
            bindings = Bindings(path)
            self.assertIn('buttons', bindings.controllers['player1'])
            with self.assertRaises(OSError): bindings.save('controller')
            self.assertEqual((path / 'controllers.json').read_text(), '{broken')
            (path / 'controllers.json').write_text(json.dumps({'buttons': {'block': -1}}))
            Bindings(path)

if __name__ == '__main__': unittest.main()
