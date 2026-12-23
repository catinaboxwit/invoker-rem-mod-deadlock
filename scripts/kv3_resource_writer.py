"""Small uncompressed KV3 v4 writer for an audited model DATA block.

Layout follows the local ValveResourceFormat BinaryKV3.Serialization source.
Other resource blocks are retained as opaque original bytes.
"""
import struct

def encode(data,format_guid,resource_strings=()):
 strings={};b4=bytearray(4);b8=bytearray();types=bytearray();blobs=[];objects=arrays=0
 def sid(s):
  if not s:return -1
  if s not in strings:strings[s]=len(strings)
  return strings[s]
 def i4(x):b4.extend(struct.pack('<i',x))
 def value(x):
  nonlocal objects,arrays
  if x is None:types.append(1)
  elif isinstance(x,bool):types.append(13 if x else 14)
  elif isinstance(x,int):
   if x in (0,1):types.append(15+x)
   else:types.append(3 if x<2**63 else 4);b8.extend(struct.pack('<q' if x<2**63 else '<Q',x))
  elif isinstance(x,float):types.append(5);b8.extend(struct.pack('<d',x))
  elif isinstance(x,bytes):types.append(7);blobs.append(x)
  elif isinstance(x,str):
   if x in resource_strings:types.extend([6|128,1])
   else:types.append(6)
   i4(sid(x))
  elif isinstance(x,list):
   types.append(8);arrays+=1;i4(len(x))
   for v in x:value(v)
  elif isinstance(x,dict):
   types.append(9);objects+=1;i4(len(x))
   for k,v in x.items():i4(sid(k));value(v)
  else:raise TypeError(type(x))
 value(data);struct.pack_into('<I',b4,0,len(strings));buf=bytearray(b4)
 while len(buf)%8:buf.append(0)
 buf.extend(b8);stringdata=b''.join(s.encode()+b'\0' for s in strings);buf.extend(stringdata);buf.extend(types)
 for blob in blobs:buf.extend(struct.pack('<I',len(blob)))
 buf.extend(struct.pack('<I',0xFFEEDD00))
 header=struct.pack('<I',0x4b563304)+format_guid+struct.pack('<IHHiiiiHHiiiiii',0,0,0,0,len(b4)//4,len(b8)//8,len(stringdata)+len(types),min(objects,65535),min(arrays,65535),len(buf),len(buf),len(blobs),sum(map(len,blobs)),0,0)
 assert len(header)==72
 return header+buf+(b''.join(blobs)+struct.pack('<I',0xFFEEDD00) if blobs else b'')

def blocks(blob):
 length,header,version,offset,count=struct.unpack_from('<IHHII',blob);assert header==12 and length==len(blob);out=[]
 for i in range(count):
  p=8+offset+i*12;tag,rel,size=struct.unpack_from('<4sII',blob,p);start=p+4+rel;out.append((tag,blob[start:start+size]))
 return version,out

def replace_data(blob,data):
 version,rows=blocks(blob);out=bytearray(struct.pack('<IHHII',0,12,version,8,len(rows)));out.extend(bytes(12*len(rows)))
 for i,(tag,old) in enumerate(rows):
  while len(out)%8:out.append(0)
  payload=data if tag==b'DATA' else old;p=16+i*12;struct.pack_into('<4sII',out,p,tag,len(out)-(p+4),len(payload));out.extend(payload)
 struct.pack_into('<I',out,0,len(out));return bytes(out)
