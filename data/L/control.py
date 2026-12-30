"""No queue variables are supplied to the policy. All times below are control ticks."""
import numpy as np

class Tracker:
    def __init__(self, mode):
        self.mode=mode
        self.lock=None
        self.sensor=[]
        self.stage=[]
    def read(self,t,encoder):
        if t==0:
            self.first=encoder.copy()
        y=float(np.max(np.abs(encoder-self.first)))
        self.sensor.append(y)
        if t>0 and self.lock is None and y>.04:
            self.lock=t-1
        if isinstance(self.mode,int):
            a=self.mode
        elif self.mode=='early':
            a=t if self.lock is None else self.lock
        elif self.mode=='wait':
            a=0 if self.lock is None else self.lock
        else:
            raise ValueError(self.mode)
        self.stage.append(a)
        return a
