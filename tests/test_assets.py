import json
import os
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame
from src.sprite_assets import AnimationClip, SpriteLibrary
from src.animation import animation_time
from src.combat import ATTACKS, attack_box
from src.fighter import Fighter
from src.settings import load_data

class AnimationTests(unittest.TestCase):
    def test_loop_and_non_loop_durations(self):
        frames = [object(), object(), object()]
        loop = AnimationClip(frames, [.1, .2, .3])
        self.assertEqual(loop.frame_index(.15), 1)
        self.assertEqual(loop.frame_index(.61), 0)
        once = AnimationClip(frames, [.1, .2, .3], False)
        self.assertEqual(once.frame_index(4), 2)
        with self.assertRaises(ValueError): AnimationClip(frames, [0, .2, .3])
    def test_attack_animation_uses_combat_clock(self):
        fighter = Fighter(load_data('characters.json')['demon'], 300)
        fighter.start_attack('light_punch')
        attack = ATTACKS['light_punch']
        fighter.attack_time = attack.startup + .01
        clip = AnimationClip([object(), object()], [.2, .3], False)
        expected = fighter.attack_time / (attack.startup + attack.active + attack.recovery) * clip.duration
        self.assertAlmostEqual(animation_time(fighter, clip, 'light_punch', 999), expected)
        self.assertIsNotNone(attack_box(fighter))

class AssetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name); self.folder = self.root / 'hero'; self.folder.mkdir()
        pygame.init(); pygame.display.set_mode((1,1))
    def tearDown(self):
        pygame.quit(); self.temp.cleanup()
    def write_manifest(self, animations):
        (self.folder/'manifest.json').write_text(json.dumps({'animations': animations}))
    def test_sheet_and_frame_files_load_and_cache(self):
        sheet = pygame.Surface((20,10), pygame.SRCALPHA); sheet.fill((255,0,0,255))
        pygame.image.save(sheet, str(self.folder/'sheet.png'))
        self.write_manifest({'idle': {'sheet':'sheet.png','frame_size':[10,10],'count':2,'frame_duration':.1},
                             'walk': {'frames':['sheet.png'], 'durations':[.2]}})
        library=SpriteLibrary(self.root); library.load_character('hero')
        self.assertEqual(len(library.get('hero','idle').frames),2)
        self.assertIsNotNone(library.get('hero','walk'))
        self.assertIs(library.render_frame(library.get('hero','idle'), 0, 1), library.render_frame(library.get('hero','idle'), 0, 1))
    def test_sheet_rectangles_and_bounds(self):
        sheet = pygame.Surface((30, 10), pygame.SRCALPHA)
        pygame.image.save(sheet, str(self.folder/'sheet.png'))
        self.write_manifest({'idle': {'sheet':'sheet.png', 'rects':[[0,0,10,10],[10,0,20,10]], 'durations':[.1,.2]},
                             'bad': {'sheet':'sheet.png', 'rects':[[25,0,10,10]], 'durations':[.1]}})
        library=SpriteLibrary(self.root); library.load_character('hero')
        self.assertEqual([frame.get_width() for frame in library.get('hero','idle').frames], [10,20])
        self.assertIsNone(library.get('hero','bad'))

    def test_missing_invalid_and_traversal_fall_back(self):
        self.write_manifest({'idle': {'sheet':'missing.png','frame_size':[10,10],'count':1},
                             'walk': {'frames':['../outside.png']}})
        library=SpriteLibrary(self.root); library.load_character('hero')
        self.assertIsNone(library.get('hero','idle')); self.assertIsNone(library.get('hero','walk'))
        self.assertEqual(len(library.errors),2)
