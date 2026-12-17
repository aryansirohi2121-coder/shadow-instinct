import copy
import os
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
from src.bindings import Bindings
from src.input_devices import InputDevices
from src.fighter import Fighter
from src.settings import ROOT, load_data

class Pad:
    def __init__(self): self.hat=(0,0); self.axes=[0.,0.]; self.buttons=[False]*12
    def get_numaxes(self): return len(self.axes)
    def get_axis(self,i): return self.axes[i]
    def get_numhats(self): return 1
    def get_hat(self,i): return self.hat
    def get_numbuttons(self): return len(self.buttons)
    def get_button(self,i): return self.buttons[i]
    def get_name(self): return 'Pad'
    def get_guid(self): return 'guid'

class MovementTests(unittest.TestCase):
    def setUp(self):
        pygame.init(); self.pad=Pad()
        self.inp=InputDevices({}, {'axes':{'horizontal':0,'vertical':1},'dead_zone':.35,'buttons':{}})
        self.inp.devices={7:self.pad}; self.inp.assign('player1',7)
    def tearDown(self): pygame.quit()
    def test_hat_physical_directions_independent_of_facing(self):
        self.inp.config['movement']='dpad'
        for hat,action in [((-1,0),'left'),((1,0),'right'),((0,1),'jump'),((0,-1),'crouch')]:
            self.pad.hat=hat
            for facing in (-1,1):
                fighter=Fighter(load_data('characters.json')['demon'],640); fighter.facing=facing
                controls=self.inp.actions('player1'); self.assertTrue(controls[action])
                fighter.update(controls,1/60)
                if action=='left': self.assertLess(fighter.vx,0)
                if action=='right': self.assertGreater(fighter.vx,0)
    def test_modes_deadzone_and_inversions(self):
        cfg=self.inp.config; self.pad.axes=[.2,-.2]; self.pad.hat=(-1,0)
        cfg['movement']='stick'; self.assertFalse(any(self.inp.actions('player1').values()))
        self.pad.axes=[.8,-.8]; self.assertTrue(self.inp.actions('player1')['right']); self.assertTrue(self.inp.actions('player1')['jump'])
        cfg['movement']='dpad'; self.assertTrue(self.inp.actions('player1')['left']); self.assertFalse(self.inp.actions('player1')['jump'])
        cfg['invert_hat_x']=True; self.assertTrue(self.inp.actions('player1')['right'])
        cfg['movement']='combined'; cfg['invert_x']=True; self.assertTrue(self.inp.actions('player1')['left'])
        cfg['movement']='custom'; cfg['movement_buttons']={'left':10,'jump':11}; self.pad.buttons[10]=True
        self.assertTrue(self.inp.actions('player1')['left']); self.assertFalse(self.inp.actions('player1')['jump'])
    def test_assignment_preferences_are_unique(self):
        preferences=self.inp.assignment_preferences(); self.inp.assign('player1',None)
        self.inp.restore_assignments(preferences); self.assertEqual(self.inp.assignments['player1'],7)
        self.assertFalse(self.inp.assign('player2',7))
    def test_custom_settings_and_conflict_persist(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)
            for name in ('controls_defaults.json','controllers_defaults.json','controls.json','controllers.json'):
                (path/name).write_text((ROOT/'data'/name).read_text())
            b=Bindings(path); b.controllers['player1']['movement']='custom'
            self.assertEqual(b.bind('controller','player1','left',0),'light_punch')
            b.bind('controller','player1','left',0,True)
            loaded=Bindings(path).controllers['player1']
            self.assertEqual(loaded['movement'],'custom'); self.assertEqual(loaded['movement_buttons']['left'],0)
            self.assertIsNone(loaded['buttons']['light_punch'])

if __name__=='__main__': unittest.main()
