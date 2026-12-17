"""Original optional sounds and music. No audio device is required to play."""
import logging
import pygame
from .settings import ROOT

class Audio:
    def __init__(self):
        self.sounds = {}
        self.available = False
        self.music_playing = False
        try:
            if not pygame.mixer.get_init(): pygame.mixer.init()
            self.available = True
            for name in ('punch', 'kick', 'block', 'perfect', 'guard_break', 'special', 'super', 'ko', 'menu'):
                path = ROOT / 'assets' / 'sounds' / (name + '.wav')
                if path.is_file():
                    try:
                        sound = pygame.mixer.Sound(str(path)); sound.set_volume(.55)
                        self.sounds[name] = sound
                    except (pygame.error, OSError) as error:
                        logging.warning('Cannot load %s: %s', path, error)
        except pygame.error:
            pass

    def play(self, name):
        sound = self.sounds.get(name)
        if self.available and sound:
            try: sound.play()
            except pygame.error: pass

    def start_music(self):
        path = ROOT / 'assets' / 'music' / 'arena_loop.wav'
        if not self.available or self.music_playing or not path.is_file(): return
        try:
            pygame.mixer.music.load(str(path)); pygame.mixer.music.set_volume(.22)
            pygame.mixer.music.play(-1); self.music_playing = True
        except (pygame.error, OSError): pass

    def stop_music(self):
        if self.available and self.music_playing:
            try: pygame.mixer.music.stop()
            except pygame.error: pass
        self.music_playing = False
