#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <pthread.h>
#include <sys/wait.h>
#include <sys/resource.h>

static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
static void until(double t){struct timespec d={(time_t)t,(long)((t-(time_t)t)*1e9)};clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&d,NULL);}
static volatile uint64_t sink;
static void *threadwork(void *arg){uint64_t x=(uintptr_t)arg+1;for(int i=0;i<1000;i++)x=x*6364136223846793005ULL+1;return (void *)(uintptr_t)x;}
int main(int argc,char **argv){
  if(argc<2)return 2;
  if(!strcmp(argv[1],"busy")){
    if(argc!=6)return 2;
    double start=atof(argv[2]),seconds=atof(argv[3]);int burst=atoi(argv[4]);
    if(seconds<=0||seconds>65)return 2;
    uint64_t x=1,blocks=0;until(start);
    double t=start;
    while((t=now())<start+seconds && access(argv[5],F_OK)!=0){
      if(burst && ((int)((t-start)*2))%2){until(start+((int)((t-start)*2)+1)*.5);continue;}
      for(int k=0;k<32768;k++)x=x*6364136223846793005ULL+1442695040888963407ULL;
      sink=x;blocks++;
    }
    struct rusage r;getrusage(RUSAGE_SELF,&r);
    printf("{\"blocks\":%llu,\"elapsed\":%.9f,\"utime\":%.9f,\"stime\":%.9f,\"nvcsw\":%ld,\"nivcsw\":%ld}\n",(unsigned long long)blocks,now()-start,r.ru_utime.tv_sec+r.ru_utime.tv_usec/1e6,r.ru_stime.tv_sec+r.ru_stime.tv_usec/1e6,r.ru_nvcsw,r.ru_nivcsw);
    return 0;
  }
  if(!strcmp(argv[1],"search")){
    if(argc!=3)return 2;FILE*f=fopen(argv[2],"rb");if(!f)return 3;
    char buf[65536];size_t n;long matches=0,bytes=0;
    while((n=fread(buf,1,sizeof(buf),f))){bytes+=n;for(size_t i=0;i+5<=n;i++)if(!memcmp(buf+i,"ALERT",5))matches++;}
    int err=ferror(f);fclose(f);printf("{\"bytes\":%ld,\"matches\":%ld}\n",bytes,matches);return err?4:0;
  }
  if(!strcmp(argv[1],"fork")||!strcmp(argv[1],"threads")){
    if(argc!=3)return 2;int n=atoi(argv[2]);if(n<1||n>256)return 2;double start=now();
    for(int i=0;i<n;i++){
      if(!strcmp(argv[1],"fork")){pid_t p=fork();if(p<0)return 5;if(p==0)_exit(0);int status;if(waitpid(p,&status,0)<0||status)return 6;}
      else{pthread_t th;void*value;if(pthread_create(&th,NULL,threadwork,(void*)(uintptr_t)i)||pthread_join(th,&value))return 7;sink=(uintptr_t)value;}
    }
    printf("{\"kind\":\"%s\",\"count\":%d,\"seconds\":%.9f}\n",argv[1],n,now()-start);return 0;
  }
  return 2;
}
