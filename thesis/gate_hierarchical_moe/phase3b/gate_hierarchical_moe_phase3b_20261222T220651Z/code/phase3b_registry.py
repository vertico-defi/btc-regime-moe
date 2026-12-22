"""Frozen Phase 3B arm, trainable-parameter and contrast registry."""
REGISTRY_VERSION='phase3b-v1'
ARMS=('Ff','Af','Nf','Fj','Aj','Nj','Sf','Sj','U')
TASKS=('Af','Nf','Fj','Aj','Nj','Sj')
FOLDS=(1,2,3)
SEEDS=(42,43,44)
PARAMETERS={'Ff':0,'Af':24,'Nf':84,'Fj':356,'Aj':380,'Nj':440,'Sf':0,'Sj':441,'U':0}
CONTRASTS={
 'C01':{'Nj':1,'Aj':-1},'C02':{'Nf':1,'Af':-1},
 'C03':{'Nj':1,'Aj':-1,'Nf':-1,'Af':1},'C04':{'Nj':1,'Nf':-1},
 'C05':{'Aj':1,'Af':-1},'C06':{'Fj':1,'Ff':-1},
 'C07':{'Sj':1,'Sf':-1},'C08':{'Nj':1,'Fj':-1},
 'C09':{'Aj':1,'Fj':-1},'C10':{'Nj':1,'Sj':-1},
 'C11':{'Nj':1,'Ff':-1},'C12':{'Nj':1,'U':-1},'C13':{'Nf':1,'Ff':-1}}
