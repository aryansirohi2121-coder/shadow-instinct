import os
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import unittest
import pygame
from src.game import Game

class FakeController:
    def __init__(self, name='Test pad'):
        self.name=name; self.axes=[0.,0.]; self.hat=(0,0); self.buttons=[False]*10
    def get_name(self): return self.name
    def get_numaxes(self): return len(self.axes)
    def get_axis(self, index): return self.axes[index]
    def get_numhats(self): return 1
    def get_hat(self, index): return self.hat
    def get_numbuttons(self): return len(self.buttons)
    def get_button(self, index): return self.buttons[index]

class Keys:
    def __init__(self, *keys): self.keys=keys
    def __getitem__(self, key): return key in self.keys

class InputTests(unittest.TestCase):
    def setUp(self):
        self.game=Game(); self.inputs=self.game.input_devices
        self.pad=FakeController(); self.inputs.devices[10]=self.pad
        self.inputs.devices[11]=FakeController('Other pad')
    def tearDown(self):
        self.game.audio.stop_music(); pygame.quit()
    def test_assignment_and_shared_keyboard(self):
        d=self.inputs
        self.assertTrue(d.assign('player1',10))
        self.assertFalse(d.assign('player2',10))
        self.assertTrue(d.assign('player2',11))
        self.assertTrue(d.assign('player1',None)); self.assertTrue(d.assign('player2',None))
        keys=Keys(pygame.K_a,pygame.K_LEFT,pygame.K_j,pygame.K_f)
        self.assertTrue(d.actions('player1',keys)['left']); self.assertTrue(d.actions('player2',keys)['left'])
        self.assertTrue(d.actions('player1',keys)['light_punch']); self.assertTrue(d.actions('player2',keys)['light_punch'])
    def test_joystick_actions_deadzone_hat_and_capabilities(self):
        self.inputs.assign('player1',10)
        self.pad.axes=[.2,-.2]
        self.assertFalse(self.inputs.actions('player1')['right'])
        self.assertFalse(self.inputs.actions('player1')['jump'])
        self.pad.axes=[-.8,0]; self.pad.hat=(0,-1); self.pad.buttons[0]=True
        actions=self.inputs.actions('player1')
        self.assertTrue(actions['left']); self.assertTrue(actions['crouch']); self.assertTrue(actions['light_punch'])
        self.pad.buttons=[]; self.pad.axes=[]
        self.assertFalse(self.inputs.actions('player1')['super'])
    def test_menu_edges_and_assigned_controller_pause(self):
        self.inputs.assign('player1',10)
        self.pad.buttons[0]=True
        self.assertIn((10,'confirm'),self.inputs.menu_presses())
        self.assertNotIn((10,'confirm'),self.inputs.menu_presses())
        self.pad.buttons[0]=False; self.inputs.menu_presses(); self.pad.buttons[0]=True
        self.assertIn((10,'confirm'),self.inputs.menu_presses())
        self.pad.buttons[0]=False; self.inputs.menu_presses()
        self.game.new_match(); self.pad.buttons[9]=True; self.game.poll_controller_menu()
        self.assertEqual(self.game.state,'pause')
    def test_disconnect_pauses_and_keyboard_fallback(self):
        self.inputs.assign('player2',10); self.game.mode='local'; self.game.new_match()
        self.game.event(pygame.event.Event(pygame.JOYDEVICEREMOVED,instance_id=10))
        self.assertEqual(self.game.state,'pause'); self.assertIsNone(self.inputs.assignments['player2'])
        self.assertIn('DISCONNECTED',self.game.disconnect_message)
        self.game.event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_DOWN))
        self.assertEqual(self.game.state,'setup')
        self.game.event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN))
        self.assertEqual(self.game.state,'pause')
        self.game.event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE))
        self.assertEqual(self.game.state,'fight')

if __name__=='__main__': unittest.main()
