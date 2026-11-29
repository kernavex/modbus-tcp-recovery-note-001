import copy,struct,unittest
from causal import check
from histories import decide
from state import Monitor
S=[1,17,1_000_000_000,31];payload='0312'+struct.pack('>IIQH',*S).hex()
def good():
    return [[.7,'tcp',0,1,8133],[1.01,'send',0,1,0,0],[1.04,'rx',0,1,0,payload],[1.05,'valid',0,0],[1.06,'publish',0,0,*S]],[[.69,'accept',8133,8],[1.,'truth',*S],[1.001,'origin',0,17],[1.02,'request',8133,0,8,0],[1.03,'emit',8133,0,8,payload]]
class Verification(unittest.TestCase):
    def test_control(self):self.assertFalse(check(*good())['defects'])
    def test_mutations(self):
        for k in ('missing_request','duplicate_pub','future_emit','future_truth','past_epoch','boundary','wrong_address','wrong_tid','wrong_conn','reverse','drop_send','duplicate_rx','reuse_conn','truncated','future_origin','origin_after_emit','origin_before_truth','duplicate_origin'):
            c,d=good();counts=None
            if k=='missing_request':d.pop(-2)
            if k=='duplicate_pub':c.append(c[-1])
            if k=='future_emit':d[-1][0]=1.07
            if k=='future_truth':d[1][0]=1.07
            if k=='past_epoch':d.insert(-1,[1.025,'truth',2,1,1025000000,31])
            if k=='boundary':c[-1][0]=1.2
            if k=='wrong_address':d[2][2]=1
            if k=='wrong_tid':d[-1][3]=1
            if k=='wrong_conn':d[-1][4]=9
            if k=='reverse':d.reverse()
            if k=='drop_send':c.pop(1)
            if k=='duplicate_rx':c.insert(3,c[2])
            if k=='reuse_conn':d.insert(1,[.8,'accept',8123,8])
            if k=='truncated':counts=(5,5);c.pop()
            if k=='future_origin':d.append([1.07,*d.pop(2)[1:]])
            if k=='origin_after_emit':d.append([1.035,*d.pop(2)[1:]])
            if k=='origin_before_truth':d.insert(1,[.99,*d.pop(2)[1:]])
            if k=='duplicate_origin':d.insert(3,list(d[2]))
            with self.subTest(mutation=k):self.assertTrue(check(c,d,counts=counts)['defects'])
    def test_same_tid_after_reconnect(self):
        c,d=good();c2,d2=good()
        for r in c2+d2:r[0]+=2
        for r in c2:
            if r[1] in ('tcp','send','rx'):r[3]=2
            if r[1]=='publish':r[5]+=1;r[6]+=2_000_000_000
        for r in d2:
            if r[1]=='truth':r[3]+=1;r[4]+=2_000_000_000
            if r[1]=='origin':r[3]+=1
            if r[1]=='accept':r[3]=9
            if r[1] in ('request','emit'):r[4]=9
        wire='0312'+struct.pack('>IIQH',*c2[-1][4:]).hex()
        c2[2][-1]=wire;d2[-1][-1]=wire
        self.assertFalse(check(c+c2,d+[[1.08,'closed',8133,8]]+d2)['defects'])
    def test_server_incarnation_swap(self):
        c,d=good()
        c.extend([[1.11,'send',0,1,1,0],[1.14,'rx',0,1,1,payload],
                  [1.15,'valid',0,1],[1.16,'publish',0,1,*S]])
        d.extend([[1.08,'closed',8133,8],[1.09,'accept',8133,9],
                  [1.12,'request',8133,1,9,0],[1.13,'emit',8133,1,9,payload]])
        self.assertIn('connection_binding',check(c,d)['defects'])
    def test_client_incarnation_swap(self):
        c,d=good()
        c.extend([[1.08,'failure',0,'OSError'],[1.09,'tcp',0,2,8133],
                  [1.11,'send',0,2,1,0],[1.14,'rx',0,2,1,payload],
                  [1.15,'valid',0,1],[1.16,'publish',0,1,*S]])
        d.extend([[1.12,'request',8133,1,8,0],[1.13,'emit',8133,1,8,payload]])
        self.assertIn('connection_binding',check(c,d)['defects'])
    def test_valid_accept_after_tcp_and_close_before_rx(self):
        c,d=good();d[0][0]=.8;d.append([1.035,'closed',8133,8])
        self.assertFalse(check(c,d)['defects'])
    def test_expiry_and_reset(self):
        s=Monitor(200);s.step('epoch',0,1);self.assertEqual(s.step('tcp',0),'TCP CONNECTED')
        s.step('reply',1);self.assertEqual(s.step('validate',2,1,0),'DATA VALIDATED')
        self.assertEqual(s.at(199),'FUNCTIONALLY AVAILABLE');self.assertEqual(s.at(200),'PROTOCOL READY')
        s.step('epoch',212,2);self.assertEqual(s.step('validate',215,1,213),'PROTOCOL READY')
        self.assertEqual(s.step('bad_contract',215),'PROTOCOL READY');self.assertEqual(s.step('disconnect',216),'DISCONNECTED')
    def test_age(self):
        self.assertEqual(decide(20,20,0,0,5),'FRESH');self.assertEqual(decide(20,15,0,0,5),'STALE')
        self.assertEqual(decide(20,15,0,1,5),'UNKNOWN')
if __name__=='__main__':unittest.main()
