"""Surgically edit string-valued fields in native KV3 v5 resources.

Keeps node types/flags, numeric lanes, binary metadata and every other value.
Layout and node walking follow the checked-in ValveResourceFormat reader.
"""
import struct,zstandard,lz4.block
from kv3_resource_writer import blocks,replace_data

def patch_fields(blob,replacements):
 data=next(v for k,v in blocks(blob)[1] if k==b'DATA');assert struct.unpack_from('<I',data)[0]==0x4b563305
 h=bytearray(data[:120]);get=lambda n:struct.unpack_from('<I',h,n)[0];method=get(20);assert get(56)==0 and get(60)==0,'Binary blobs not supported'
 def decompress(buf,size):
  if method==0:return bytearray(buf)
  if method==1:return bytearray(lz4.block.decompress(buf,uncompressed_size=size))
  assert method==2;return bytearray(zstandard.ZstdDecompressor().decompress(buf,max_output_size=size))
 a=decompress(data[120:120+get(76)],get(72));b=decompress(data[120+get(76):120+get(76)+get(84)],get(80));assert len(data)==120+get(76)+get(84)
 def lanes(buf,start,counts):
  out={};at=start
  for width,count in zip((1,2,4,8),counts):
   if count:at=(at+width-1)//width*width
   out[width]=[at,at+width*count];at+=width*count
  return out,at
 acount=[get(n) for n in (28,64,32,36)];bcount=[get(n) for n in (88,92,96,100)];al,ae=lanes(a,0,acount);bl,be=lanes(b,get(108)*4,bcount);assert ae==len(a);strings=a[al[1][0]:al[1][1]].split(b'\0');assert strings[-1]==b'';strings=strings[:-1];ns=struct.unpack_from('<i',a,al[4][0])[0];assert len(strings)==ns
 ptr={k:v[0] for k,v in bl.items()};aptr={k:v[0] for k,v in al.items()};aptr[1]=al[1][1];aptr[4]+=4;obj=0;typ=be;found={};locations=[]
 def take(fmt,width,aux=False):
  lane=aptr if aux else ptr;buf=a if aux else b;at=lane[width];lane[width]+=width;return struct.unpack_from(fmt,buf,at)[0]
 def kind():
  nonlocal typ
  t=b[typ];typ+=1
  if t&128:typ+=1
  if t&64:typ+=1
  return t&63
 def string(i):return strings[i].decode() if 0<=i<len(strings) else ''
 def value(t,path,aux=False):
  nonlocal obj
  if t in (1,13,14,15,16,17,18,26,27):return
  if t in (2,22,23):take('<B',1,aux);return
  if t in (20,21):take('<H',2,aux);return
  if t in (11,12,19):take('<I',4,aux);return
  if t in (3,4,5):take('<Q',8,aux);return
  if t==6:
   at=ptr[4];old=string(take('<i',4))
   if path in replacements:
    new=replacements[path];sid=len(strings);strings.append(new.encode());struct.pack_into('<i',b,at,sid);found[path]={'before':old,'after':new};locations.append(at)
   return
  if t==9:
   n=struct.unpack_from('<i',b,obj)[0];obj+=4
   for _ in range(n):
    child=kind();name=string(take('<i',4));value(child,path+(name,))
   return
  if t==8:
   for i in range(take('<i',4)):value(kind(),path+(i,))
   return
  if t in (10,24,25):
   n=take('<i',4) if t==10 else take('<B',1);child=kind()
   for i in range(n):value(child,path+(i,),t==25)
   return
  raise AssertionError((t,path))
 value(kind(),());assert set(found)==set(replacements),(set(found),set(replacements));assert obj==get(108)*4 and typ==be+get(40)
 for width in ptr:assert ptr[width]==bl[width][1]
 for width in aptr:assert aptr[width]==al[width][1]
 olda=bytes(a);oldb=decompress(data[120+get(76):],get(80));check=bytearray(b)
 for at in locations:check[at:at+4]=oldb[at:at+4]
 assert check==oldb,'Non-target data changed'
 parts={w:bytes(a[s:e]) for w,(s,e) in al.items()};parts[1]=b'\0'.join(strings)+b'\0';p4=bytearray(parts[4]);struct.pack_into('<i',p4,0,len(strings));parts[4]=bytes(p4);newa=bytearray()
 for w in (1,2,4,8):
  if parts[w]:
   while len(newa)%w:newa.append(0)
   newa.extend(parts[w])
 struct.pack_into('<I',h,28,len(parts[1]));struct.pack_into('<I',h,20,0);struct.pack_into('<H',h,26,0)
 for at,n in [(48,len(newa)+len(b)),(52,len(newa)+len(b)),(72,len(newa)),(76,len(newa)),(80,len(b)),(84,len(b))]:struct.pack_into('<I',h,at,n)
 return replace_data(blob,bytes(h)+newa+b),{'fields':[{ 'path':list(k),**v} for k,v in found.items()],'all_other_node_bytes_flags_and_values_preserved':True}
