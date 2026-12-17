"""Validated, persistent input preferences. Defaults are never written on load."""
import copy
import json
from pathlib import Path
import pygame

ACTIONS = ('left','right','jump','crouch','light_punch','heavy_punch','light_kick','heavy_kick','block','dodge','special','rage','super','pause')
BUTTON_ACTIONS = ACTIONS[4:]

class Bindings:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.keyboard_defaults = self._read('controls_defaults.json', {})
        for group in ('player1', 'player2', 'player1_alternative', 'player2_alternative'):
            if not isinstance(self.keyboard_defaults.get(group), dict): self.keyboard_defaults[group] = {}
        self.controller_defaults = self._read('controllers_defaults.json', {})
        # Keep incomplete or missing default files usable without writing over them.
        self.controller_defaults.setdefault('axes', {'horizontal': 0, 'vertical': 1})
        self.controller_defaults.setdefault('buttons', {})
        self.controller_defaults.setdefault('menu', {})
        for group in ('axes', 'buttons', 'menu'):
            if not isinstance(self.controller_defaults[group], dict): self.controller_defaults[group] = {}
        self.keyboard = copy.deepcopy(self.keyboard_defaults)
        raw = self._read('controls.json', {})
        for group, mapping in raw.items():
            if group not in self.keyboard or not isinstance(mapping, dict): continue
            for action, key in mapping.items():
                if action in ACTIONS and key is None:
                    self.keyboard[group][action] = None; continue
                if action not in ACTIONS or not isinstance(key, str): continue
                try: pygame.key.key_code(key)
                except (ValueError, TypeError): continue
                self.keyboard[group][action] = key
        self.controllers = {}
        raw = self._read('controllers.json', {})
        for player in ('player1', 'player2'):
            config = copy.deepcopy(self.controller_defaults)
            # Old configurations apply to both players; new files may override each.
            self._merge_controller(config, raw)
            self._merge_controller(config, raw.get('players', {}).get(player, {}) if isinstance(raw.get('players'), dict) else {})
            self.controllers[player] = config
        self.raw_controller = raw
        self.assignments = raw.get('assignments', {}) if isinstance(raw.get('assignments'),dict) else {}

    def _read(self, name, fallback):
        try:
            data = json.loads((self.directory / name).read_text(encoding='utf8'))
            return data if isinstance(data, dict) else copy.deepcopy(fallback)
        except (OSError, ValueError): return copy.deepcopy(fallback)

    @staticmethod
    def _merge_controller(config, raw):
        if not isinstance(raw, dict): return
        dead = raw.get('dead_zone')
        if isinstance(dead, (int, float)) and not isinstance(dead, bool) and .05 <= dead <= .95: config['dead_zone'] = dead
        for group in ('axes','buttons','menu'):
            obj = raw.get(group)
            if not isinstance(obj, dict): continue
            for action, value in obj.items():
                if group == 'buttons' and action in config[group] and value is None:
                    config[group][action] = None; continue
                if action in config[group] and isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 255:
                    config[group][action] = value
        if isinstance(raw.get('dpad'), bool): config['dpad'] = raw['dpad']
        if raw.get('movement') in ('dpad','stick','combined','custom'): config['movement'] = raw['movement']
        for key in ('invert_x','invert_y','invert_hat_x','invert_hat_y'):
            if isinstance(raw.get(key), bool): config[key] = raw[key]
        movement_buttons=raw.get('movement_buttons')
        if isinstance(movement_buttons, dict):
            config.setdefault('movement_buttons', {})
            for action,value in movement_buttons.items():
                if action in ACTIONS[:4] and (value is None or isinstance(value,int) and not isinstance(value,bool) and 0 <= value <= 255):
                    config['movement_buttons'][action]=value

    def save(self, kind):
        target = self.directory / ('controls.json' if kind == 'keyboard' else 'controllers.json')
        if target.exists():
            try:
                existing = json.loads(target.read_text(encoding='utf8'))
                if not isinstance(existing, dict): raise ValueError('expected an object')
            except (ValueError, OSError) as exc:
                raise OSError('Invalid settings file; repair it before saving: '+str(target)) from exc
        if kind == 'keyboard': data = self.keyboard
        else:
            data = copy.deepcopy(self.raw_controller)
            data['players'] = self.controllers
            data['assignments'] = self.assignments
        # Replace only after a complete write; callers report write failures.
        temp = target.with_suffix('.json.tmp')
        temp.write_text(json.dumps(data, indent=2)+'\n', encoding='utf8')
        temp.replace(target)
        if kind != 'keyboard': self.raw_controller = data

    def conflict(self, kind, player, action, value):
        if kind == 'keyboard':
            for group in (player, player+'_alternative'):
                for other, existing in self.keyboard.get(group, {}).items():
                    if other != action and existing == value: return other
        else:
            for other, existing in self.controllers[player]['buttons'].items():
                if other != action and existing == value: return other
            for other, existing in self.controllers[player].get('movement_buttons', {}).items():
                if other != action and existing == value: return other
        return None

    def bind(self, kind, player, action, value, replace=False):
        conflict = self.conflict(kind, player, action, value)
        if conflict and not replace: return conflict
        if kind == 'keyboard':
            if conflict:
                for group in (player, player+'_alternative'):
                    if self.keyboard.get(group, {}).get(conflict) == value:
                        self.keyboard[group][conflict] = None
            self.keyboard[player][action] = value
        else:
            config = self.controllers[player]
            buttons = config.setdefault('movement_buttons', {}) if action in ACTIONS[:4] else config['buttons']
            if conflict:
                group = config.setdefault('movement_buttons', {}) if conflict in ACTIONS[:4] else config['buttons']
                group[conflict] = None
            buttons[action] = value
        self.save(kind)
        return None

    def reset(self, kind, player):
        if kind == 'keyboard':
            for group in (player, player+'_alternative'):
                self.keyboard[group] = copy.deepcopy(self.keyboard_defaults.get(group, {}))
        else: self.controllers[player] = copy.deepcopy(self.controller_defaults)
        self.save(kind)
