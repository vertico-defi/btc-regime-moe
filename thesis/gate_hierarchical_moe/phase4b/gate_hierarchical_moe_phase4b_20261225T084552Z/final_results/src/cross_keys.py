"""Frozen Phase 4B keys. No filesystem, RNG, training or execution on import."""
from dataclasses import dataclass
from itertools import product

SEEDS = (42,43,44)
FOLDS = (1,2,3)
CONDITIONS = ('X1','X2')
ARMS = ('A','N')
PROTOCOL = 'cd1f4fa0808d5d5cd03ec47d8f9def6758f9be8e323335086522558494e23e0c'
PARENT_DESIGN = '4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37'
PARENT_CONFIG = 'c54144ed90be3af691d48415a28f912e6c9514abb6af485dfa514b0d1ca25142'

@dataclass(frozen=True,order=True)
class Key:
    fold: int
    e: int
    g: int
    condition: str
    arm: str

    def __post_init__(self):
        if any(type(x) is not int for x in (self.fold,self.e,self.g)):
            raise ValueError('fold and both seeds must be Python int')
        if self.fold not in FOLDS or self.e not in SEEDS or self.g not in SEEDS:
            raise ValueError('unregistered fold or seed')
        if type(self.condition) is not str or type(self.arm) is not str or self.condition not in CONDITIONS or self.arm not in ARMS:
            raise ValueError('unregistered policy')

    @property
    def cell(self):
        return (self.fold,self.e,self.g)

    @property
    def inherited(self):
        return self.e == self.g

    @property
    def year(self):
        return 2022 + self.fold

    @property
    def name(self):
        return f'fold{self.fold}_e{self.e}_g{self.g}_{self.condition}_{self.arm}_p20'

    @property
    def upstream(self):
        return f'fold{self.fold}_seed{self.e}'

    @property
    def parent_key(self):
        return Key(self.fold,self.e,self.e,self.condition,self.arm)

    @property
    def coord(self):
        return (SEEDS.index(self.e),SEEDS.index(self.g),
                CONDITIONS.index(self.condition),ARMS.index(self.arm))

    @property
    def policy(self):
        return f'{self.condition}|{self.arm}|p20'

def cell_keys(f,e,g):
    return tuple(Key(f,e,g,x,a) for x,a in product(CONDITIONS,ARMS))

CELLS = tuple(product(FOLDS,SEEDS,SEEDS))
NEW_CELLS = tuple(c for c in CELLS if c[1]!=c[2])
KEYS = tuple(k for c in CELLS for k in cell_keys(*c))
NEW = tuple(k for k in KEYS if not k.inherited)
INHERITED = tuple(k for k in KEYS if k.inherited)
PILOT = cell_keys(1,42,43)
PILOT_CONTROLS = tuple(k.parent_key for k in PILOT)
if (len(set(k.name for k in KEYS)),len(NEW),len(INHERITED),len(NEW_CELLS))!=(108,72,36,18):
    raise RuntimeError('invalid phase 4B inventory')

