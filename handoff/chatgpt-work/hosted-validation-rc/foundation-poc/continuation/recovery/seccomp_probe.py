import ctypes,errno,os,socket
class Filter(ctypes.Structure):_fields_=[('code',ctypes.c_ushort),('jt',ctypes.c_ubyte),('jf',ctypes.c_ubyte),('k',ctypes.c_uint)]
class Prog(ctypes.Structure):_fields_=[('len',ctypes.c_ushort),('filter',ctypes.POINTER(Filter))]
b=[(0x20,0,0,0),(0x15,0,1,257),(0x06,0,0,0x50000|errno.EPERM),(0x06,0,0,0x7fff0000)]
a=(Filter*len(b))(*[Filter(*x) for x in b]);l=ctypes.CDLL(None,use_errno=True)
assert l.prctl(38,1,0,0,0)==0
assert l.prctl(22,2,ctypes.byref(Prog(len(b),a)))==0,ctypes.get_errno()
try:open('/etc/hostname');print('FAIL')
except PermissionError:print('kernel open denied')
