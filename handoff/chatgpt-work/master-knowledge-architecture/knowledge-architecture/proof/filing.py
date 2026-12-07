"""Bounded shared filing entry point. It does not fetch a network source or infer source rights."""
from catalog import KINDS,canonical,digest,now
class FilingService:
 def __init__(self,catalog):self.catalog=catalog
 def file(self,envelope):
  e=dict(envelope);kind=e.get('kind');expected=KINDS.get(kind)
  if expected is not None and 'cabinet' not in e:e['cabinet']=expected
  try:
   if not expected:raise ValueError('unknown record type requires classification review')
   result=self.catalog.put(**e)
   return {'outcome':'duplicate' if result.get('duplicate') else 'filed','route':expected,'result':result,'known_at_is_server_assigned':True}
  except (ValueError,RuntimeError) as error:
   # Metadata-only rejection receipt: never retain unauthorized source payload bytes.
   receipt={'input_sha256':digest(canonical(envelope)),'error':str(error),'kind':kind,'raw_payload_retained':False}
   with self.catalog.connect() as c:c.execute('INSERT INTO control(record_id,action,at,reason) VALUES(?,?,?,?)',(e.get('record_id'),'filing_rejected',now(),canonical(receipt).decode()))
   return {'outcome':'review_required','receipt':receipt}
