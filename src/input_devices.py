"""Keyboard and joystick input, independent of combat and menu state.

Button numbers are SDL joystick indices and can differ between models. Edit
controllers.json to suit a device; unavailable buttons and axes are ignored.
"""
import pygame

class InputDevices:
    def __init__(self, keyboard, config):
        self.keyboard = keyboard
        self.config = config
        self.player_configs = None
        self.devices = {}  # SDL instance id -> initialized joystick
        self.assignments = {'player1': None, 'player2': None}  # None is keyboard
        self.previous_menu = {}
        pygame.joystick.init()
        for index in range(pygame.joystick.get_count()):
            self.add(index)

    def add(self, index):
        try:
            device = pygame.joystick.Joystick(index)
            device.init()
            self.devices[device.get_instance_id()] = device
        except pygame.error:
            return None
        return device.get_instance_id()

    def remove(self, instance):
        device = self.devices.pop(instance, None)
        if device is None:
            return []
        affected = [p for p, assigned in self.assignments.items() if assigned == instance]
        for player in affected:
            self.assignments[player] = None
        self.previous_menu.pop(instance, None)
        return affected

    def assign(self, player, instance):
        if instance is not None and (instance not in self.devices or any(
                p != player and assigned == instance for p, assigned in self.assignments.items())):
            return False
        self.assignments[player] = instance
        return True

    def choices(self, player):
        return [None] + [ident for ident in self.devices if all(
            p == player or assigned != ident for p, assigned in self.assignments.items())]

    def cycle(self, player, direction):
        options = self.choices(player)
        current = self.assignments[player]
        self.assign(player, options[(options.index(current) + direction) % len(options)])

    def label(self, player):
        ident = self.assignments[player]
        return 'KEYBOARD' if ident is None else self.devices[ident].get_name()

    def assignment_preferences(self):
        result={}
        for player,ident in self.assignments.items():
            if ident is None: result[player]=None; continue
            device=self.devices.get(ident)
            if device is None: continue
            try:
                guid=device.get_guid(); name=device.get_name()
                matches=[i for i,d in self.devices.items() if d.get_guid()==guid and d.get_name()==name]
                result[player]={'guid':guid,'name':name,'ordinal':matches.index(ident)}
            except (pygame.error, AttributeError, ValueError): continue
        return result

    def restore_assignments(self, preferences):
        if not isinstance(preferences, dict): return
        for player in self.assignments:
            pref=preferences.get(player)
            if not isinstance(pref, dict): continue
            try:
                matches=[i for i,d in self.devices.items() if d.get_guid()==pref.get('guid') and d.get_name()==pref.get('name')]
                ordinal=pref.get('ordinal',0)
                if isinstance(ordinal,int) and 0 <= ordinal < len(matches): self.assign(player,matches[ordinal])
            except (pygame.error, AttributeError): continue

    @staticmethod
    def _button(device, index):
        try:
            return isinstance(index, int) and 0 <= index < device.get_numbuttons() and bool(device.get_button(index))
        except pygame.error:
            return False

    def _directions(self, device, config=None):
        try:
            config = config or self.config
            axes = config.get('axes', {})
            def axis(name, default):
                index = axes.get(name, default)
                return device.get_axis(index) if isinstance(index, int) and 0 <= index < device.get_numaxes() else 0
            x, y = axis('horizontal', 0), axis('vertical', 1)
            dead = max(.05, min(.95, float(config.get('dead_zone', .35))))
            mode = config.get('movement', 'combined' if config.get('dpad', True) else 'stick')
            hx, hy = device.get_hat(0) if mode in ('dpad','combined') and device.get_numhats() else (0, 0)
            if mode not in ('stick','combined'): x=y=0
            if config.get('invert_x', False): x=-x
            if config.get('invert_y', False): y=-y
            if config.get('invert_hat_x', False): hx=-hx
            if config.get('invert_hat_y', False): hy=-hy
            if mode == 'custom':
                return {action: self._button(device, config.get('movement_buttons', {}).get(action))
                        for action in ('left','right','jump','crouch')}
            return {'left': x < -dead or hx < 0, 'right': x > dead or hx > 0,
                    'jump': y < -dead or hy > 0, 'crouch': y > dead or hy < 0}
        except (pygame.error, TypeError, ValueError):
            return dict.fromkeys(('left', 'right', 'jump', 'crouch'), False)

    def keyboard_actions(self, player, keys):
        result = {}
        for mapping in (self.keyboard.get(player, {}), self.keyboard.get(player + '_alternative', {})):
            for action, name in mapping.items():
                try:
                    pressed = bool(keys[pygame.key.key_code(name)])
                except (ValueError, IndexError, KeyError, TypeError):
                    pressed = False
                result[action] = result.get(action, False) or pressed
        return result

    def actions(self, player, keys=None):
        ident = self.assignments[player]
        if ident is None:
            return self.keyboard_actions(player, pygame.key.get_pressed() if keys is None else keys)
        device = self.devices.get(ident)
        if device is None:
            return {}
        config = self.player_configs[player] if self.player_configs else self.config
        result = self._directions(device, config)
        for action, index in config.get('buttons', {}).items():
            result[action] = self._button(device, index)
        return result

    def menu_presses(self, setup_player=None):
        """Return newly pressed navigation actions per controller, once per hold."""
        presses = []
        for ident, device in list(self.devices.items()):
            # Fixed menu controls stay usable even after changing combat binds.
            player = next((p for p, assigned in self.assignments.items() if assigned == ident), setup_player)
            config = self.player_configs.get(player, self.config) if self.player_configs else self.config
            # Menus use physical directions, regardless of combat movement mode or inversion.
            direction = self._directions(device, {'axes': config.get('axes', {}),
                                                   'dead_zone': config.get('dead_zone', .35),
                                                   'movement': 'combined'})
            now = {'left': direction['left'], 'right': direction['right'],
                   'up': direction['jump'], 'down': direction['crouch']}
            for action, index in {'confirm': 0, 'back': 1, 'tab': 2, 'reset': 3, 'pause': 9}.items():
                now[action] = self._button(device, index)
            previous = self.previous_menu.get(ident, {})
            presses.extend((ident, action) for action, held in now.items() if held and not previous.get(action))
            self.previous_menu[ident] = now
        return presses
