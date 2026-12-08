"""Real libzstd streaming with explicit intermediate-copy versus direct output."""
import base64
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import random
import signal

cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
assert int((cg/'memory.max').read_text())==128*2**20
assert int((cg/'pids.max').read_text())==16
available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
assert available>3*1024*1024
def expired(signum,frame):raise RuntimeError('60-second fixture deadline')
signal.signal(signal.SIGALRM,expired);signal.alarm(60)
libpath=Path('/usr/lib/libzstd.so.1.6.0');lib=C.CDLL(str(libpath))
class Buffer(C.Structure):_fields_=[('ptr',C.c_void_p),('size',C.c_size_t),('pos',C.c_size_t)]
lib.ZSTD_versionString.restype=C.c_char_p
lib.ZSTD_compressBound.argtypes=[C.c_size_t];lib.ZSTD_compressBound.restype=C.c_size_t
lib.ZSTD_compress.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_int];lib.ZSTD_compress.restype=C.c_size_t
lib.ZSTD_createDStream.argtypes=[];lib.ZSTD_createDStream.restype=C.c_void_p
lib.ZSTD_freeDStream.argtypes=[C.c_void_p];lib.ZSTD_freeDStream.restype=C.c_size_t
lib.ZSTD_initDStream.argtypes=[C.c_void_p];lib.ZSTD_initDStream.restype=C.c_size_t
lib.ZSTD_decompressStream.argtypes=[C.c_void_p,C.POINTER(Buffer),C.POINTER(Buffer)];lib.ZSTD_decompressStream.restype=C.c_size_t
lib.ZSTD_isError.argtypes=[C.c_size_t];lib.ZSTD_isError.restype=C.c_uint
lib.ZSTD_getErrorName.argtypes=[C.c_size_t];lib.ZSTD_getErrorName.restype=C.c_char_p
def check(result):
    if lib.ZSTD_isError(result):raise ValueError(lib.ZSTD_getErrorName(result).decode())
    return result
def compress(data):
    src=C.create_string_buffer(data);out=C.create_string_buffer(lib.ZSTD_compressBound(len(data)))
    size=check(lib.ZSTD_compress(out,len(out),src,len(data),3))
    return out.raw[:size]
def split_pages(ranges):
    segments=[]
    for start,length in ranges:
        while length:
            take=min(length,4096-start%4096);segments.append((start,take));start+=take;length-=take
    return segments
def decode(encoded,ranges,mode,chunk,full_size):
    segments=split_pages(ranges)
    assert segments and all(n>0 and n<=4096 for _,n in segments)
    assert all(segments[i][0]+segments[i][1]<=segments[i+1][0] for i in range(len(segments)-1))
    dest=[C.create_string_buffer(b'\xa5'*(length+32)) for _,length in segments]
    src=C.create_string_buffer(encoded);scratch=C.create_string_buffer(4096)
    input_offset=0;inp=Buffer(C.addressof(src),min(chunk,len(encoded)),0)
    stream=lib.ZSTD_createDStream();assert stream
    check(lib.ZSTD_initDStream(stream))
    total=copies=temporary=calls=0;index=0;end=segments[-1][0]+segments[-1][1];last_result=1
    try:
        while total<end:
            if inp.pos==inp.size and input_offset+inp.size<len(encoded):
                input_offset+=inp.size;inp=Buffer(C.addressof(src)+input_offset,min(chunk,len(encoded)-input_offset),0)
            if mode=='direct':
                while index<len(segments) and total>=sum(segments[index]):index+=1
                assert index<len(segments)
                start,length=segments[index]
                direct=total>=start
                if direct:
                    offset=total-start;capacity=length-offset;ptr=C.addressof(dest[index])+16+offset
                else:capacity=min(4096,start-total);ptr=C.addressof(scratch)
            else:direct=False;capacity=4096;ptr=C.addressof(scratch)
            out=Buffer(ptr,capacity,0);previous_input=inp.pos
            last_result=check(lib.ZSTD_decompressStream(stream,C.byref(out),C.byref(inp)));calls+=1
            produced=out.pos;assert produced<=capacity
            if mode=='intermediate':
                for j,(start,length) in enumerate(segments):
                    lo=max(total,start);hi=min(total+produced,start+length)
                    if lo<hi:
                        C.memmove(C.addressof(dest[j])+16+lo-start,C.addressof(scratch)+lo-total,hi-lo);copies+=hi-lo
                temporary+=produced
            elif not direct:temporary+=produced
            total+=produced
            if last_result==0 and total<end:raise ValueError('frame ended before requested output')
            if produced==0 and inp.pos==previous_input:raise ValueError('input exhausted without decoding progress')
            assert calls<100000,'call bound'
        if end==full_size and last_result!=0:raise ValueError('full-range output without complete frame')
        payload=[]
        for buf,(_,length) in zip(dest,segments):
            assert buf.raw[:16]==b'\xa5'*16 and buf.raw[16+length:32+length]==b'\xa5'*16,'guard changed'
            payload.append(buf.raw[16:16+length])
        return dict(mode=mode,chunk=chunk,calls=calls,decoded_bytes=total,input_consumed=input_offset+inp.pos,
                    copied_bytes=copies,temporary_output_bytes=temporary,output_bytes=sum(map(len,payload)),
                    output_sha256=hashlib.sha256(b''.join(payload)).hexdigest(),guards_intact=True),payload
    finally:check(lib.ZSTD_freeDStream(stream))

size=128*1024
repeated=(b'Omarchy-system-output-'*7000)[:size]
mixed=random.Random(20261207).randbytes(size//2)+(b'abcdefgh'*8192)
assert len(repeated)==len(mixed)==size
layouts={'full':[(0,size)],'prefix':[(8192,16384)],'holes':[(0,4096),(16384,4096),(65536,4096)],
         'last-byte':[(size-1,1)],'unaligned':[(512,1024),(8193,4095)]}
records=[];inputs=[];negatives=[]
for name,data in [('repeated',repeated),('mixed',mixed)]:
    encoded=compress(data)
    inputs.append(dict(name=name,size=len(data),sha256=hashlib.sha256(data).hexdigest(),compressed_size=len(encoded),
                       compressed_sha256=hashlib.sha256(encoded).hexdigest(),compressed_base64=base64.b64encode(encoded).decode()))
    for layout,ranges in layouts.items():
        expected=[data[start:start+length] for start,length in split_pages(ranges)]
        for chunk in (17,4096):
            pair=[]
            for mode in ('intermediate','direct'):
                r,payload=decode(encoded,ranges,mode,chunk,size)
                assert payload==expected,(name,layout,mode,chunk)
                r.update(data=name,layout=layout,ranges=ranges);records.append(r);pair.append(r)
            assert pair[0]['output_sha256']==pair[1]['output_sha256']
            assert pair[0]['copied_bytes']==pair[0]['output_bytes'] and pair[1]['copied_bytes']==0
    for bad_name,bad in [('bad-magic',bytes([encoded[0]^255])+encoded[1:]),('truncated',encoded[:-8])]:
        for mode in ('intermediate','direct'):
            try:decode(bad,[(0,size)],mode,4096,size)
            except ValueError as exc:negatives.append(dict(data=name,case=bad_name,mode=mode,error=str(exc)))
            else:raise AssertionError((bad_name,mode,'unexpected success'))
signal.alarm(0)
print(json.dumps(dict(library=lib.ZSTD_versionString().decode(),library_sha256=hashlib.sha256(libpath.read_bytes()).hexdigest(),
                      header_sha256=hashlib.sha256(Path('/usr/include/zstd.h').read_bytes()).hexdigest(),cgroup=str(cg),
                      adaptation='User-space output layout derived from 0302; real libzstd streaming; no Btrfs or kernel execution.',
                      inputs=inputs,cases=records,negative_cases=negatives)))
