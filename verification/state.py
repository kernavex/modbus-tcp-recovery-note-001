"""Read-side acceptance monitor. tick() must also be called on expiry, without inbound traffic."""
class Monitor:
    def __init__(self, ttl):
        self.ttl=ttl;self.up=False;self.protocol=False;self.sample=None;self.contract=True;self.epoch=None
    def step(self,event,t,epoch=None,gen=None):
        if event=='disconnect':
            self.up=False;self.protocol=False;self.sample=None
        elif event=='tcp':self.up=True;self.protocol=False;self.sample=None
        elif event=='reply' and self.up:self.protocol=True
        elif event=='epoch':
            self.epoch=epoch;self.sample=None
        elif event=='bad_contract':self.contract=False;self.sample=None
        elif event=='restore_contract':self.contract=True
        elif event=='validate' and self.protocol and self.contract and epoch==self.epoch and gen is not None and 0<=t-gen<self.ttl:
            self.sample=(epoch,gen)
            return 'DATA VALIDATED'
        return self.at(t)
    def at(self,t):
        if not self.up:return 'DISCONNECTED'
        if not self.protocol:return 'TCP CONNECTED'
        if self.contract and self.sample and self.sample[0]==self.epoch and 0<=t-self.sample[1]<self.ttl:return 'FUNCTIONALLY AVAILABLE'
        return 'PROTOCOL READY'
