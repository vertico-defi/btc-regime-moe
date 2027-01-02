from book import Tape

class BoundedTape(Tape):
    def __init__(self,max_messages,source_log=None):
        super().__init__()
        self.limit=max_messages
        self.exhausted=False
        self.source_log=source_log

    def invalidate(self,t):
        super().invalidate(t)
        if self.source_log:self.source_log.append('invalidate',t)

    def accept(self,message,received_ms):
        if len(self.queue)>=self.limit:
            self.exhausted=True
            raise ValueError('shadow input queue exhausted')
        accepted=super().accept(message,received_ms)
        if accepted and self.source_log:
            self.source_log.append('book',received_ms,self.queue[-1][1])
        return accepted

