"""Validate slot-level pilot feed evidence without exporting individual quotes."""
from decimal import Decimal,InvalidOperation

def audit(rows,reset_times,minimum_streak=601):
 if type(minimum_streak) is not int or minimum_streak<1:raise ValueError('invalid streak requirement')
 resets=sorted(reset_times)
 if any(type(x) is not int or x<0 for x in resets):raise ValueError('invalid feed reset time')
 r=0;last_slot=None;last_quote=None;streak=best=count=valid=missing=reused=max_age=0
 for row in rows:
  t,exchange,receive,book_id,bid,bid_size,ask,ask_size=row
  if type(t) is not int or t%100 or (last_slot is not None and t<=last_slot):raise ValueError('nonmonotone slot clock')
  if last_slot is not None and t!=last_slot+100:streak=0
  last_slot=t;count+=1
  while r<len(resets) and resets[r]<=t:last_quote=None;r+=1
  if bid is None:
   if any(x is not None for x in (exchange,receive,book_id,bid_size,ask,ask_size)):raise ValueError('partial missing book')
   streak=0;missing+=1;continue
  if type(exchange) is not int or type(receive) is not int or exchange<=0 or not exchange<=receive<=t or t-exchange>2000:raise ValueError('book unavailable at slot')
  try:
   ident=int(book_id);values=tuple(Decimal(str(x)) for x in (bid,bid_size,ask,ask_size))
  except (TypeError,ValueError,InvalidOperation) as exc:raise ValueError('invalid book fields') from exc
  if ident<0 or any(not x.is_finite() or x<=0 for x in values) or values[0]>=values[2]:raise ValueError('invalid best book')
  current=(ident,exchange,receive,*values)
  if last_quote is not None:
   if ident==last_quote[0]:
    if current!=last_quote:raise ValueError('duplicate identity changed')
    reused+=1
   elif ident<last_quote[0] or exchange<last_quote[1] or receive<last_quote[2]:raise ValueError('backward book identity or clock')
  last_quote=current;streak+=1;best=max(best,streak);valid+=1;max_age=max(max_age,t-exchange)
 if best<minimum_streak:raise ValueError('insufficient uninterrupted valid slots')
 return {'slots':count,'valid_slots':valid,'missing_slots':missing,'max_consecutive_valid_slots':best,'reused_slots':reused,'maximum_source_age_ms':max_age}
