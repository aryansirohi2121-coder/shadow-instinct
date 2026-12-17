import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import unittest
from unittest.mock import patch
import pygame
from src.audio import Audio
from src.fighter import Fighter
from src.combat import ATTACKS, resolve_hit
from src.settings import load_data

class GuardAndAudioTests(unittest.TestCase):
    def setUp(self):
        data=load_data('characters.json'); self.attacker=Fighter(data['demon'],300); self.defender=Fighter(data['apex'],390)
        self.defender.facing=-1
    def hit(self, name):
        self.attacker.attack_name=name; self.attacker.attack_time=ATTACKS[name].startup+.01; self.attacker.attack_connected=False
        return resolve_hit(self.attacker,self.defender)
    def test_back_guard_tracks_facing_and_blocks_mid(self):
        self.defender.update({'right':True},1/60)
        self.assertTrue(self.defender.blocking)
        self.assertTrue(self.hit('heavy_punch')['blocked'])
        self.assertEqual(self.defender.perfect_window,0)
    def test_low_guard_does_not_block_mid_and_stance_locks_during_stun(self):
        self.defender.update({'right':True,'crouch':True},1/60)
        hit=self.hit('heavy_punch'); self.assertFalse(hit['blocked'])
        self.defender.hit_stun=0; self.defender.blocking=True; self.defender.crouching=True
        self.hit('light_kick'); self.defender.update({'block':False},.01)
        self.assertTrue(self.defender.blocking); self.assertTrue(self.defender.crouching)
        self.defender.update({'dodge':True},.01); self.assertEqual(self.defender.dodge_time,0)
    def test_perfect_guard_gives_one_bounded_counter(self):
        self.defender.update({'block':True},1/60); self.assertTrue(self.hit('light_punch')['perfect'])
        self.defender.blocking=False; self.defender.block_stun=0
        self.defender.start_attack('light_punch'); self.defender.attack_time=ATTACKS['light_punch'].startup+.01
        self.attacker.hit_stun=0
        result=resolve_hit(self.defender,self.attacker)
        self.assertTrue(result['counter']); self.assertEqual(self.defender.counter_window,0)
    def test_audio_loads_and_silence_without_device(self):
        pygame.mixer.init(); audio=Audio()
        self.assertIn('punch',audio.sounds); audio.start_music(); self.assertTrue(audio.music_playing)
        audio.stop_music(); pygame.mixer.quit()
        with patch('pygame.mixer.get_init',return_value=None), patch('pygame.mixer.init',side_effect=pygame.error('no device')):
            silent=Audio(); self.assertFalse(silent.available); silent.play('punch'); silent.start_music()

if __name__=='__main__': unittest.main()
