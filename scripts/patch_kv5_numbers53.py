"""Edit selected numeric KV3-v5 leaves without rounding other lanes or blobs."""
import struct
import lz4.block
import zstandard

def patch(block,targets,*,decoded=None):
    assert struct.unpack_from('<I',block)[0]==0x4b563305
    get=lambda off:struct.unpack_from('<I',block,off)[0]
    method=get(20);assert method in (1,2);c1,c2=get(76),get(84)
    def unpack(raw,n):return lz4.block.decompress(raw,uncompressed_size=n) if method==1 else zstandard.ZstdDecompressor().decompress(raw,max_output_size=n)
    raws=[bytearray(unpack(block[120:120+c1],get(72))),bytearray(unpack(block[120+c1:120+c1+c2],get(80)))];lanes=[];specs=[[(1,28),(2,64),(4,32),(8,36)],[(1,88),(2,92),(4,96),(8,100)]];starts=[]
    for b in (0,1):
        pos=0 if b==0 else get(108)*4;starts.append(pos);d={}
        for width,head in specs[b]:
            count=get(head)
            if count:pos=(pos+width-1)//width*width
            d[width]=bytearray(raws[b][pos:pos+count*width]);pos+=count*width
        lanes.append(d)
        if b==1:type_start=pos
    string_count=struct.unpack_from('<I',lanes[0][4])[0];strings=[];pos=0
    for _ in range(string_count):end=lanes[0][1].index(0,pos);strings.append(lanes[0][1][pos:end].decode());pos=end+1
    cursors=[{1:pos,2:0,4:4,8:0},{1:0,2:0,4:0,8:0}];types=bytearray(raws[1][type_start:type_start+get(40)]);ti=0;oi=0;found=[];inserts=[[],[]]
    def number(b,width,fmt):
        off=cursors[b][width];cursors[b][width]+=width;return struct.unpack_from('<'+fmt,lanes[b][width],off)[0],off
    def typ():
        nonlocal ti
        at=ti;t=types[ti];ti+=1
        if t&128:ti+=1
        if t&64:ti+=1
        return t&63,at
    def text():
        index,_=number(1,4,'i');return strings[index] if 0<=index<len(strings) else ''
    def value(t,at,b,path):
        nonlocal oi
        if path in targets:
            wanted=targets[path]
            if t in (15,16,17,18,26,27):
                assert at is not None
                width=4 if isinstance(wanted,int) else 8
                types[at]=(types[at]&192)|(11 if width==4 else 5)
                inserts[b].append((width,cursors[b][width],len(found),struct.pack('<i' if width==4 else '<d',wanted)));found.append(path);return wanted
            assert t in (2,3,4,5,11,12,19,20,21,22,23),(path,t)
        constants={1:None,13:True,14:False,15:0,16:1,17:0.,18:1.,26:0,27:1}
        if t in constants:return constants[t]
        numeric={2:(1,'B'),3:(8,'q'),4:(8,'Q'),5:(8,'d'),11:(4,'i'),12:(4,'I'),19:(4,'f'),20:(2,'h'),21:(2,'H'),22:(1,'b'),23:(1,'B')}
        if t in numeric:
            width,fmt=numeric[t];v,off=number(b,width,fmt)
            if path in targets:struct.pack_into('<'+fmt,lanes[b][width],off,targets[path]);found.append(path);v=targets[path]
            return v
        if t==6:return text()
        if t==7:return None # Blob bytes are retained opaque after the two buffers.
        if t==9:
            n=struct.unpack_from('<i',raws[1],oi*4)[0];oi+=1;result={}
            for _ in range(n):
                kind,where=typ();key=text();result[key]=value(kind,where,1,path+(key,))
            return result
        if t==8:
            n,_=number(1,4,'i');result=[]
            for i in range(n):
                kind,where=typ();result.append(value(kind,where,1,path+(i,)))
            return result
        if t in (10,24,25):
            n,_=number(1,4 if t==10 else 1,'i' if t==10 else 'B');kind,where=typ();lane=0 if t==25 else 1
            return [value(kind,where,lane,path+(i,)) for i in range(n)]
        raise AssertionError((t,path))
    root,where=typ();document=value(root,where,1,())
    if decoded is not None:decoded.append(document)
    assert set(found)==set(targets) and len(found)==len(targets),(len(found),len(targets));assert ti==len(types) and oi==get(108)
    for b in (0,1):
        for width in (1,2,4,8):assert cursors[b][width]==len(lanes[b][width]),(b,width,cursors[b][width],len(lanes[b][width]))
        for width in (4,8):
            selected=[(at,sequence,payload) for w,at,sequence,payload in inserts[b] if w==width]
            if selected:
                old=lanes[b][width];result=bytearray();last=0
                for at,sequence,payload in sorted(selected):result.extend(old[last:at]);result.extend(payload);last=at
                result.extend(old[last:]);lanes[b][width]=result
    header=bytearray(block[:120]);rebuilt=[]
    for b in (0,1):
        raw=bytearray(raws[b][:starts[b]])
        for width,head in specs[b]:
            data=lanes[b][width];struct.pack_into('<I',header,head,len(data)//width)
            if data:
                while len(raw)%width:raw.append(0)
            raw.extend(data)
        if b==1:raw.extend(types);raw.extend(raws[1][type_start+get(40):])
        rebuilt.append(bytes(raw))
    compress=lambda b:lz4.block.compress(b,store_size=False) if method==1 else zstandard.ZstdCompressor(level=3).compress(b)
    packed=[compress(raw) for raw in rebuilt];struct.pack_into('<I',header,48,len(rebuilt[0])+len(rebuilt[1]));struct.pack_into('<I',header,52,get(52)-c1-c2+len(packed[0])+len(packed[1]))
    for b in (0,1):struct.pack_into('<II',header,72+8*b,len(rebuilt[b]),len(packed[b]))
    return bytes(header)+packed[0]+packed[1]+block[120+c1+c2:]

def decode_numbers(block):
    """Inspect exact numeric/string leaves. Opaque blobs are returned as None."""
    result=[]
    patch(block,{},decoded=result)
    return result[0]

def replace_block(resource,tag,payload):
    from kv3_resource_writer import blocks
    version,rows=blocks(resource);out=bytearray(struct.pack('<IHHII',0,12,version,8,len(rows))+bytes(12*len(rows)))
    for i,(kind,data) in enumerate(rows):
        while len(out)%8:out.append(0)
        p=16+i*12;value=payload if kind==tag else data;struct.pack_into('<4sII',out,p,kind,len(out)-(p+4),len(value));out.extend(value)
    struct.pack_into('<I',out,0,len(out));return bytes(out)
