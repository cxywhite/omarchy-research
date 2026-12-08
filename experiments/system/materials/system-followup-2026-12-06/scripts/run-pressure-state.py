"""Execute the original oomd pressure-duration state machine with fake time."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

TASK=Path(__file__).resolve().parents[1]
SOURCE=TASK/'sources/toolchain-and-systemd-downloads/oomd-util.c'
OUT=TASK/'evidence/pressure-state-original-01'
OUT.mkdir(exist_ok=False)
text=SOURCE.read_text(encoding='utf-8')
body=text[text.index('int oomd_pressure_above('):text.index('uint64_t oomd_pgscan_rate(')]
header=r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
typedef uint64_t usec_t;
typedef struct {struct {uint64_t avg10;}memory_pressure;uint64_t mem_pressure_limit,mem_pressure_limit_hit_start,mem_pressure_duration_usec;}OomdCGroupContext;
typedef struct {OomdCGroupContext *item;}Hashmap;
typedef struct {int count;}Set;
static Set storage;static usec_t clock_usec;
#define assert(x) do{if(!(x)){fprintf(stderr,"check %s line %d\n",#x,__LINE__);exit(73);}}while(0)
#define _cleanup_set_free_
#define ENOMEM 12
#define CLOCK_MONOTONIC 1
#define now(clock) clock_usec
#define HASHMAP_FOREACH_KEY(ctx,key,h) for(int i=0;i<1;i++)if(((ctx)=(h)->item,(key)=NULL,1))
#define TAKE_PTR(p) (p)
static Set *set_new(void*p){(void)p;storage.count=0;return &storage;}
static int set_put(Set*s,OomdCGroupContext*c){(void)c;s->count++;return 1;}
static bool set_isempty(Set*s){return !s->count;}
'''
main=r'''
int main(void){
 int t[]={100,101,110,111,121,122,132,133,134,144,154,160,161,171};
 int pressure[]={49,55,55,55,55,61,61,49,61,61,61,60,61,61};
 int expected[2][14]={{0,0,0,0,1,1,1,0,0,0,1,1,1,1},{0,0,0,0,0,0,1,0,0,1,1,0,0,1}};
 for(int policy=0;policy<2;policy++){
  OomdCGroupContext c={.mem_pressure_limit=policy?60:50,.mem_pressure_duration_usec=(policy?10:20)*1000000ULL};
  Hashmap h={&c};Set *selected=NULL;
  for(int i=0;i<14;i++){
   clock_usec=t[i]*1000000ULL;c.memory_pressure.avg10=pressure[i];
   int got=oomd_pressure_above(&h,&selected);assert(got==expected[policy][i]);
   printf("{\"policy\":\"%s\",\"time_seconds\":%d,\"pressure_percent\":%d,\"hit_start_seconds\":%llu,\"selected\":%d}\n",policy?"omarchy-60-10":"baseline-50-20",t[i],pressure[i],(unsigned long long)(c.mem_pressure_limit_hit_start/1000000),got);
  }
 }
 return 0;
}
'''
(OUT/'original-pressure.c').write_text(header+body+main,encoding='utf-8')
(OUT/'extracted-original.c').write_text(body,encoding='utf-8')
zig=TASK/'sources/portable-toolchain/zig-windows-x86_64-0.13.0/zig.exe'
exe=OUT/'original-pressure.exe'
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(TASK/'evidence/mm-build-01/zig-global-cache'),ZIG_LOCAL_CACHE_DIR=str(OUT/'zig-local-cache'))
command=[str(zig),'cc','-target','x86_64-windows-gnu','-O1','-o',str(exe),str(OUT/'original-pressure.c')]
build=subprocess.run(command,capture_output=True,text=True,env=env)
(OUT/'build.json').write_text(json.dumps(dict(command=command,exit_code=build.returncode,stdout=build.stdout,stderr=build.stderr),indent=2),encoding='utf-8')
assert build.returncode==0,build.stderr
r=subprocess.run([str(exe)],capture_output=True,text=True)
record=dict(source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
            adaptation='Original oomd_pressure_above body; one-entry Hashmap, Set and clock adapters; allocation never fails; no kill backend.',
            exit_code=r.returncode,stderr=r.stderr,cases=[json.loads(line) for line in r.stdout.splitlines()])
(OUT/'results.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
assert r.returncode==0 and len(record['cases'])==28
print(json.dumps(record,indent=2))
