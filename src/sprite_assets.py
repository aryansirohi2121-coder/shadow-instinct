"""Load optional, user-supplied character animations once at startup.

Frames share a bottom-center origin. Broken or missing files are reported and
skipped, allowing the original procedural renderer to keep the game playable.
"""
import json
import logging
from pathlib import Path
import pygame

LOG = logging.getLogger(__name__)

class AnimationClip:
    def __init__(self, frames, durations, loop=True):
        if not frames or len(frames) != len(durations) or any(d <= 0 for d in durations):
            raise ValueError('A clip needs frames and a positive duration for every frame')
        self.frames = frames
        self.durations = durations
        self.loop = loop
        self.duration = sum(durations)

    def frame_index(self, elapsed):
        elapsed = max(0.0, elapsed)
        elapsed = elapsed % self.duration if self.loop else min(elapsed, self.duration)
        for i, duration in enumerate(self.durations):
            if elapsed < duration:
                return i
            elapsed -= duration
        return len(self.frames) - 1

    def frame(self, elapsed):
        return self.frames[self.frame_index(elapsed)]

class SpriteLibrary:
    def __init__(self, root):
        self.root = Path(root)
        self.clips = {}
        self.images = {}
        self.rendered = {}
        self.errors = []

    def _image(self, path):
        path = path.resolve()
        if path not in self.images:
            image = pygame.image.load(str(path))
            # convert_alpha requires a display; retaining the image works in tests too.
            self.images[path] = image.convert_alpha() if pygame.display.get_surface() else image
        return self.images[path]

    def load_character(self, key):
        directory = (self.root / key).resolve()
        manifest = directory / 'manifest.json'
        if not manifest.is_file():
            return
        try:
            data = json.loads(manifest.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            self.errors.append(f'{manifest}: {exc}')
            LOG.warning('Skipping invalid manifest %s: %s', manifest, exc)
            return
        for name, spec in data.get('animations', {}).items():
            try:
                frames = self._frames(directory, spec)
                durations = spec.get('durations', [spec.get('frame_duration', .12)] * len(frames))
                self.clips[(key, name)] = AnimationClip(frames, durations, spec.get('loop', True))
            except (OSError, ValueError, KeyError, TypeError, pygame.error) as exc:
                self.errors.append(f'{key}/{name}: {exc}')
                LOG.warning('Skipping animation %s/%s: %s', key, name, exc)

    def _path(self, directory, name):
        path = (directory / name).resolve()
        if not path.is_relative_to(directory):
            raise ValueError('Asset path must stay inside the character directory')
        return path

    def _frames(self, directory, spec):
        if 'frames' in spec:
            names = spec['frames']
            if not isinstance(names, list) or not names:
                raise ValueError('frames must be a nonempty list')
            return [self._image(self._path(directory, name)) for name in names]
        sheet = self._image(self._path(directory, spec['sheet']))
        if 'rects' in spec:
            rects = spec['rects']
            if not isinstance(rects, list) or not rects:
                raise ValueError('rects must be a nonempty list')
            result = []
            for values in rects:
                rect = pygame.Rect(values)
                if rect.width <= 0 or rect.height <= 0 or not sheet.get_rect().contains(rect):
                    raise ValueError('A frame rectangle is outside the sprite sheet')
                result.append(sheet.subsurface(rect).copy())
            return result
        width, height = spec['frame_size']
        count = spec['count']
        if not all(isinstance(v, int) and not isinstance(v, bool) and v > 0 for v in (width, height, count)):
            raise ValueError('frame_size and count must be positive integers')
        columns = sheet.get_width() // width
        rows = sheet.get_height() // height
        if not columns or count > columns * rows or sheet.get_width() % width or sheet.get_height() % height:
            raise ValueError('Sheet dimensions or frame count do not match frame_size')
        return [sheet.subsurface(pygame.Rect((i % columns)*width, (i // columns)*height, width, height)).copy() for i in range(count)]

    def get(self, key, name):
        return self.clips.get((key, name))

    def render_frame(self, clip, elapsed, facing):
        """Cache scaled and flipped frames so no transformation occurs per draw."""
        index = clip.frame_index(elapsed)
        cache_key = (id(clip), index, facing < 0)
        if cache_key not in self.rendered:
            frame = clip.frames[index]
            if facing < 0: frame = pygame.transform.flip(frame, True, False)
            width = max(1, round(frame.get_width() * 192 / frame.get_height()))
            self.rendered[cache_key] = pygame.transform.smoothscale(frame, (width, 192))
        return self.rendered[cache_key]
