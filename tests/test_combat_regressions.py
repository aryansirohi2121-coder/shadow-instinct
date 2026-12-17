"""Combat boundaries and rendering fallback used by every roster member."""
import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import unittest
import pygame
from src.animation import draw_sprite_or_fighter
from src.combat import ATTACKS, attack_box, resolve_hit
from src.fighter import Fighter
from src.settings import load_data
from src.sprite_assets import SpriteLibrary

class CombatRegressionTests(unittest.TestCase):
    def setUp(self):
        data = load_data('characters.json')
        self.a = Fighter(data['demon'], 300)
        self.b = Fighter(data['apex'], 390)

    def test_active_window_and_facing(self):
        for facing in (1, -1):
            self.a.facing = facing
            self.a.attack_name = 'heavy_punch'
            move = ATTACKS['heavy_punch']
            self.a.attack_time = move.startup - .001
            self.assertIsNone(attack_box(self.a))
            self.a.attack_time = move.startup
            box = attack_box(self.a)
            self.assertIsNotNone(box)
            self.assertEqual(box.left if facing == 1 else box.right, int(self.a.x + 24 * facing))
            self.a.attack_time = move.startup + move.active
            self.assertIsNone(attack_box(self.a))

    def test_perfect_guard_counter_is_consumed_on_hit(self):
        self.b.blocking = True
        self.b.perfect_window = .1
        self.a.start_attack('light_punch')
        self.a.attack_time = ATTACKS['light_punch'].startup
        self.assertTrue(resolve_hit(self.a, self.b)['perfect'])
        self.b.facing = -1
        self.b.blocking = False
        self.assertTrue(self.b.start_attack('light_punch'))
        self.b.attack_time = ATTACKS['light_punch'].startup
        self.assertTrue(resolve_hit(self.b, self.a)['counter'])
        self.assertEqual(self.b.counter_window, 0)

    def test_uppercut_launch_is_capped(self):
        self.a.attack_name = 'uppercut'
        self.a.attack_time = ATTACKS['uppercut'].startup
        for expected in (1, 2, 2):
            self.a.attack_connected = False
            self.assertIsNotNone(resolve_hit(self.a, self.b))
            self.assertEqual(self.b.juggle_hits, expected)

    def test_missing_sprite_draws_fallback(self):
        pygame.init()
        try:
            surface = pygame.Surface((640, 720))
            before = pygame.image.tobytes(surface, 'RGB')
            draw_sprite_or_fighter(surface, self.a, 0, SpriteLibrary('/nonexistent'))
            self.assertNotEqual(before, pygame.image.tobytes(surface, 'RGB'))
        finally:
            pygame.quit()

if __name__ == '__main__': unittest.main()
