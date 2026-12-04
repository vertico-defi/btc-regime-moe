import sys
sys.path.insert(0,'src')
from forward_book import OKXBook,BookGap

def test_sequence_and_recovery():
 b=OKXBook();snapshot={'seqId':10,'prevSeqId':-1,'ts':'1000','bids':[[str(100-i), '1'] for i in range(25)],'asks':[[str(101+i),'2'] for i in range(25)]};b.apply('snapshot',snapshot,1000000000);assert len(b.top20()[0])==20
 b.apply('update',{'seqId':15,'prevSeqId':10,'ts':'1100','bids':[['100','0'],['99.5','3']],'asks':[]},1100000000);assert b.top20()[0][0]==(99.5,3.0)
 try:b.apply('update',{'seqId':18,'prevSeqId':16,'ts':'1200','bids':[],'asks':[]},1200000000);assert False
 except BookGap:pass
 try:b.top20();assert False
 except BookGap:pass
 b.apply('snapshot',snapshot,1300000000);assert b.seq==10
if __name__=='__main__':test_sequence_and_recovery();print('snapshot, update, sequence-gap invalidation, and resnapshot passed')
