/* Small ATtiny412 simulator for testing the candle firmware.
 * Runs the real machine code and models the parts the firmware uses:
 * CPU (AVRxt timing), CLKCTRL, SLPCTRL, RSTCTRL, WDT, CPUINT, RTC + PIT, PORTA,
 * TCA0 (single slope), TCB0 (free running), ADC0 (supply measurement), NVMCTRL (EEPROM).
 * Written from the ATtiny212/412 datasheet and the avr-libc register header.
 * Known errata that matter here are included: writing RTC.CTRLA resets the shared
 * prescaler, and the PIT stops when the RTC is disabled.
 * Time is counted in picoseconds. Built as a shared library, driven from Python. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
#define RAM0 0x3F00
#define MSK 1000000000ULL              /* 1 ms in ps */
enum { RUN, IDLE, STDBY, PDOWN };
static struct S {
  u16 fl[2048]; u8 m[0x4000]; u8 ee[128], eb[32]; u32 emask; int eaddr;
  u16 pc; u8 r[32], sreg; u16 sp;
  u64 t, p20, p32, next32, sleep_since;
  int slp, inisr, noint, ccp_n, ccp_key;
  int clk, pend_clk; u64 pend_t;        /* 0 = OSC20M 1 = ULP32K */
  u64 now32;                            /* 32k ticks */
  u32 psc; u16 cnt, per, cmp; u8 rtc_a, rtc_busy[4], pit_busy, pit_a; u16 w_per,w_cmp,w_cnt; u8 w_a, w_pit;
  u32 wdt_c; int wdt_busy; u8 wdt_new;
  u8 tmp_rtc,tmp_tca,tmp_tcb,tmp_adc,tmp_nvm;
  u32 tca_div; u16 tcnt,tper,tcmp,tcmpb; int tcmpbv; u16 bcnt,bccmp; u32 tcb_div;
  u64 adc_done; int adc_on; u64 adc_en_t; u16 adc_res;
  u64 ee_until; u8 pin_prev, ext_dock, porflag;
  u64 rf_on_t; int rf_pow; const u64 *edge; u32 ne, ie; u8 env;
  double vdd, led_peak, vref;
  /* statistics */
  u64 led_hi, led_hi_mark; double q[8]; u64 tm[4], tm_fast; u64 t_rf; u16 sp_min; u32 hits[2048];
  u32 wd_resets, bad_op, bad_mem, ccp_fail, overclock, ovf_n; u16 bad_pc, bad_addr; int led_pin; u64 led_max_on, led_edge;
  float *lt; u32 nlt, clt; u64 lt_step, lt_next, lt_acc;
} s;

static double cur_mcu(void){                     /* mA, datasheet typical values at 3 V */
  if(s.slp==STDBY) return .0007; if(s.slp==PDOWN) return (s.m[0x100]&15)||(s.pit_a&1)?.0007:.0001;
  if(s.clk==0){ double f=20.0/(s.m[0x61]&1?(int[]){2,4,8,16,32,64,2,2,6,10,12,24,48}[(s.m[0x61]>>1)&15]:1);
    return s.slp==IDLE ? .3+.06*f : .55+.21*f; }
  return s.slp==IDLE ? .004 : .010; }
static u64 clkper(void){
  u64 p=s.clk?s.p32:s.p20; if(s.m[0x61]&1) p*=(int[]){2,4,8,16,32,64,2,2,6,10,12,24,48,1,1,1}[(s.m[0x61]>>1)&15]; return p; }
static int env_at(void){ while(s.ie<s.ne && s.edge[s.ie]<=s.t){ s.ie++; s.env^=1; } return s.env; }
static int pinval(int n){
  if(s.m[0x400]>>n&1){ if(n==3&&(s.m[0xA00]&1)&&(s.m[0xA01]&0x10)) return s.led_pin; return s.m[0x404]>>n&1; }
  if((s.m[0x410+n]&7)==4) return 0;
  if(n==6) return s.ext_dock;
  if(n==1) return s.rf_pow && s.t-s.rf_on_t>3*MSK && env_at();
  if(n==0) return 1;
  return 0; }
static void pins(void){
  int pw=(s.m[0x400]&4)&&(s.m[0x404]&4);
  if(pw&&!s.rf_pow) s.rf_on_t=s.t;
  s.rf_pow=pw;
  for(int n=0;n<8;n++){ int v=pinval(n),o=s.pin_prev>>n&1; if(v==o) continue; s.pin_prev^=1<<n;
    int isc=s.m[0x410+n]&7; if(s.slp>=STDBY&&n!=6&&n!=2) continue;
    if(isc==1||(isc==2&&v)||(isc==3&&!v)) s.m[0x409]|=1<<n; } }
static double slot;               /* light trace: mean duty per slot */
static void led_time(u64 a,u64 b,int on){        /* LED level is `on` from a to b */
  if(on!=s.led_pin){ s.led_pin=on; s.led_edge=a; }
  if(on&&b-s.led_edge>s.led_max_on) s.led_max_on=b-s.led_edge;
  if(on) s.led_hi+=b-a;
  while(s.lt && b>=s.lt_next){ if(on) slot+=s.lt_next-a; a=s.lt_next; s.lt_next+=s.lt_step;
    if(s.nlt<s.clt) s.lt[s.nlt++]=(float)(slot/s.lt_step); slot=0; }
  if(on) slot+=b-a; }
static void tca_run(u64 cyc,u64 t0,u64 pp){      /* advance TCA0 by cyc CPU clocks from t0 */
  if(!(s.m[0xA00]&1)||s.slp>=STDBY){ led_time(t0,t0+cyc*pp,(s.m[0x400]&s.m[0x404])>>3&1); return; }
  static const int dv[]={1,2,4,8,16,64,256,1024}; u32 D=dv[(s.m[0xA00]>>1)&7]; int en=s.m[0xA01]&0x10;
  while(cyc){
    u32 next = s.tcnt<s.tcmp ? s.tcmp : (u32)s.tper+1; if(next>(u32)s.tper+1) next=(u32)s.tper+1;
    u64 need=(u64)(next-s.tcnt)*D-s.tca_div; u64 n=need<cyc?need:cyc;
    led_time(t0,t0+n*pp,en?s.tcnt<s.tcmp:(s.m[0x404]>>3&1)); t0+=n*pp; cyc-=n;
    u64 k=s.tca_div+n; s.tcnt+=k/D; s.tca_div=k%D;
    if(s.tcnt>s.tper){ s.tcnt=0; s.m[0xA0B]|=1; if(s.tcmpbv){ s.tcmp=s.tcmpb; s.tcmpbv=0; } } } }
static void tcb_run(u64 cyc){ if(!(s.m[0xA40]&1)||s.slp>=STDBY) return;
  u32 D=((s.m[0xA40]>>1)&3)==1?2:1; u64 k=s.tcb_div+cyc; u64 n=k/D; s.tcb_div=k%D;
  s.bcnt=(u16)((s.bcnt+n)%((u64)s.bccmp+1)); }
static void do_reset(u8 why);
static void tick32(void){
  s.now32++;
  for(int i=0;i<4;i++) if(s.rtc_busy[i]&&!--s.rtc_busy[i]){ if(i==0){ s.rtc_a=s.w_a; } if(i==1) s.cnt=s.w_cnt; if(i==2) s.per=s.w_per; if(i==3) s.cmp=s.w_cmp; }
  if(s.pit_busy&&!--s.pit_busy) s.pit_a=s.w_pit;
  int run=(s.rtc_a&1);
  if(run){ s.psc++;
    int per=(s.pit_a>>3)&15; if((s.pit_a&1)&&per&&!(s.psc&((4u<<(per-1))-1))) s.m[0x153]|=1;
    if((s.slp<STDBY||(s.slp==STDBY&&(s.rtc_a&0x80)))&&!(s.psc&((1u<<((s.rtc_a>>3)&15))-1))){
      if(s.cnt>=s.per&&s.cnt==s.per){ s.cnt=0; s.m[0x143]|=1; s.ovf_n++; } else s.cnt++;
      if(s.cnt==s.cmp) s.m[0x143]|=2; } }
  if(s.wdt_busy&&!--s.wdt_busy) s.m[0x100]=s.wdt_new, s.wdt_c=0;
  int wp=s.m[0x100]&15; if(wp){ if(++s.wdt_c>=(8u<<(wp-1))*32){ s.wd_resets++; do_reset(8); } } }
static void adv(u64 cyc){                        /* let time pass */
  u64 pp=clkper(),dt=cyc*pp,t0=s.t; tca_run(cyc,t0,pp); tcb_run(cyc); s.t+=dt;
  s.q[0]+=cur_mcu()*dt; s.tm[s.slp]+=dt; if(!s.clk) s.tm_fast+=dt;
  if(s.rf_pow){ s.t_rf+=dt; s.q[1]+=(s.t-s.rf_on_t<3*MSK?.9:3.8)*dt; }
  while(s.t>=s.next32){ s.next32+=s.p32; tick32(); }
  if(s.pend_clk>=0&&s.t>=s.pend_t){ s.clk=s.pend_clk; s.pend_clk=-1; }
  if(s.adc_on&&s.t>=s.adc_done){ s.adc_on=0; s.adc_res=(u16)(s.vref/s.vdd*1023+.5); if(s.adc_res>1023) s.adc_res=1023; s.m[0x60B]|=1; }
  pins(); }
static u8 rd(u16 a){
  if(a>=0x8000&&a<0x9000){ u16 w=s.fl[(a-0x8000)>>1]; return a&1?w>>8:w; }
  if(a>=RAM0&&a<0x4000) return s.m[a];
  if(a>=0x1400&&a<0x1480) return s.ee[a-0x1400];
  if(a>=0x1100&&a<0x1340) return s.m[a];
  switch(a){
    case 0: return s.m[0x400]; case 1: return s.m[0x404];
    case 2: case 0x408:{ u8 v=0; for(int i=0;i<8;i++) v|=pinval(i)<<i; return v; }
    case 3: return s.m[0x409];
    case 0x3D: return s.sp; case 0x3E: return s.sp>>8; case 0x3F: return s.sreg;
    case 0x63: return (s.pend_clk>=0)|(s.clk||1?0x20:0)|(s.clk==0?0x10:0);
    case 0x101: return s.wdt_busy>0;
    case 0x141: return (s.rtc_busy[0]?1:0)|(s.rtc_busy[1]?2:0)|(s.rtc_busy[2]?4:0)|(s.rtc_busy[3]?8:0);
    case 0x148: s.tmp_rtc=s.cnt>>8; return s.cnt; case 0x149: return s.tmp_rtc;
    case 0x151: return s.pit_busy>0;
    case 0xA20: s.tmp_tca=s.tcnt>>8; return s.tcnt; case 0xA21: return s.tmp_tca;
    case 0xA4A: s.tmp_tcb=s.bcnt>>8; return s.bcnt; case 0xA4B: return s.tmp_tcb;
    case 0x610: s.tmp_adc=s.adc_res>>8; s.m[0x60B]&=~1; return s.adc_res; case 0x611: return s.tmp_adc;
    case 0x1002: return s.t<s.ee_until?2:0;
  }
  if(a==0x1C||a==0x1D||a==0x1E||a==0x1F||a==0x34||a==0x40||a==0x50||(a>=0x60&&a<0x64)||a==0xA0||a==0x100||(a>=0x140&&a<0x160)||(a>=0x400&&a<0x418)||(a>=0x600&&a<0x620)||(a>=0xA00&&a<0xA50)||(a>=0x1000&&a<0x1010)) return s.m[a];
  s.bad_mem++; s.bad_addr=a; s.bad_pc=s.pc; return 0; }
static int prot(int key){ if(s.ccp_n>0&&s.ccp_key==key) return 1; s.ccp_fail++; s.bad_pc=s.pc; return 0; }
static void wr(u16 a,u8 v){
  if(a>=RAM0&&a<0x4000){ s.m[a]=v; return; }
  if(a>=0x1400&&a<0x1480){ int o=a-0x1400; s.eb[o&31]=v; s.emask|=1u<<(o&31); s.eaddr=o&~31; return; }
  switch(a){
    case 0: s.m[0x400]=v; return; case 1: s.m[0x404]=v; return; case 3: case 0x409: s.m[0x409]&=~v; return;
    case 0x1C: case 0x1D: case 0x1E: case 0x1F: s.m[a]=v; return;
    case 0x34: s.ccp_key=v; s.ccp_n=5; return;
    case 0x3D: s.sp=(s.sp&0xFF00)|v; return; case 0x3E: s.sp=(s.sp&0xFF)|v<<8; return; case 0x3F: s.sreg=v; return;
    case 0x40: s.m[0x40]&=~v; return; case 0x50: s.m[a]=v; return;
    case 0x60: if(prot(0xD8)){ s.m[a]=v; int n=(v&3)?1:0; if(n!=s.clk){ s.pend_clk=n;
        s.pend_t=s.t+2*clkper()+(n?2*s.p32:12000000ULL); } } return;
    case 0x61: if(prot(0xD8)) s.m[a]=v; return;
    case 0x100: if(s.wdt_busy) s.bad_mem++; if(prot(0xD8)){ s.wdt_new=v; s.wdt_busy=96; } return;
    case 0x140: s.w_a=v; s.rtc_busy[0]=3; s.psc=0; return;
    case 0x142: s.m[a]=v; return; case 0x143: s.m[a]&=~v; return; case 0x147: s.m[a]=v; return;
    case 0x148: case 0x14A: case 0x14C: s.tmp_rtc=v; return;
    case 0x149: s.w_cnt=v<<8|s.tmp_rtc; s.rtc_busy[1]=3; return;
    case 0x14B: s.w_per=v<<8|s.tmp_rtc; s.rtc_busy[2]=3; return;
    case 0x14D: if(s.rtc_busy[3]) s.bad_mem++; s.w_cmp=v<<8|s.tmp_rtc; s.rtc_busy[3]=3; return;
    case 0x150: if(s.pit_busy) s.bad_mem++; s.w_pit=v; s.pit_busy=3; return; case 0x152: s.m[a]=v; return; case 0x153: s.m[a]&=~v; return;
    case 0x401: s.m[0x400]|=v; return; case 0x402: s.m[0x400]&=~v; return; case 0x405: s.m[0x404]|=v; return; case 0x406: s.m[0x404]&=~v; return;
    case 0x400: case 0x404: s.m[a]=v; return;
    case 0x608: if((v&1)&&(s.m[0x600]&1)){ int dv=2<<(s.m[0x602]&7); int id[]={0,16,32,64,128,256,0,0}; u64 c=dv*(id[s.m[0x603]>>5]+15ULL+s.m[0x605]);
        s.adc_on=1; s.adc_done=s.t+c*clkper(); } return;
    case 0x60B: s.m[a]&=~v; return;
    case 0xA05: if((v&0x0C)==0x08){ s.tcnt=0; s.tca_div=0; if(s.tcmpbv){ s.tcmp=s.tcmpb; s.tcmpbv=0; } } if((v&0x0C)==0x0C&&!(s.m[0xA00]&1)){ s.tcnt=0; s.tper=0xFFFF; s.tcmp=0; s.tcmpbv=0; s.tca_div=0; s.m[0xA01]=0; } return;
    case 0xA0B: s.m[a]&=~v; return;
    case 0xA20: case 0xA26: case 0xA28: case 0xA36: case 0xA38: s.tmp_tca=v; return;
    case 0xA21: s.tcnt=v<<8|s.tmp_tca; return; case 0xA27: s.tper=v<<8|s.tmp_tca; return; case 0xA29: s.tcmp=v<<8|s.tmp_tca; return;
    case 0xA39: s.tcmpb=v<<8|s.tmp_tca; s.tcmpbv=1; return;
    case 0xA4A: case 0xA4C: s.tmp_tcb=v; return; case 0xA4B: s.bcnt=v<<8|s.tmp_tcb; return; case 0xA4D: s.bccmp=v<<8|s.tmp_tcb; return;
    case 0x1000: if(prot(0x9D)&&v==3){ for(int i=0;i<32;i++) if(s.emask>>i&1) s.ee[s.eaddr+i]=s.eb[i]; s.emask=0; s.ee_until=s.t+4*MSK; } return;
  }
  if(a==0xA0||(a>=0x410&&a<0x418)||(a>=0x600&&a<0x610)||a==0xA00||a==0xA01||a==0xA40||a==0xA41){ s.m[a]=v; return; }
  s.bad_mem++; s.bad_addr=a; s.bad_pc=s.pc; }
static void do_reset(u8 why){
  u8 dk=s.ext_dock; u8 fl=s.m[0x40]|why; memset(s.m,0,0x1100);
  s.m[0x40]=fl; s.m[0x61]=0x11; s.clk=0; s.pend_clk=-1; s.slp=RUN; s.inisr=0; s.pc=0; s.sreg=0; s.sp=0x3FFF; s.ccp_n=0;
  memset(s.rtc_busy,0,4); s.rtc_a=s.pit_a=0; s.pit_busy=0; s.cnt=0; s.per=0xFFFF; s.cmp=0; s.psc=0; s.wdt_busy=0; s.wdt_c=0;
  s.tcnt=0; s.tper=0xFFFF; s.tcmp=0; s.tcmpbv=0; s.tca_div=0; s.bcnt=0; s.bccmp=0; s.adc_on=0; s.emask=0; s.ext_dock=dk; s.pin_prev=dk<<6; s.rf_pow=0; }
#define C 1
#define Z 2
#define N 4
#define V 8
#define Sg 16
#define Hf 32
#define T_ 64
static void fz(u8 v,int c,int vv,int h,int keepz){ u8 f=s.sreg&(0xC0); int z=v==0; if(keepz) z=z&&(s.sreg&Z);
  if(c)f|=C; if(z)f|=Z; if(v&0x80)f|=N; if(vv)f|=V; if(((v>>7)^vv)&1)f|=Sg; if(h)f|=Hf; s.sreg=f; }
static void flog(u8 v){ u8 f=s.sreg&(0xC0|Hf|C); if(!v)f|=Z; if(v&0x80)f|=N|Sg; s.sreg=f; }
static u8 fadd(u8 a,u8 b,int c){ int r=a+b+c; u8 v=r; fz(v,r>255,((a^v)&(b^v))>>7,((a&15)+(b&15)+c)>15,0); return v; }
static u8 fsub(u8 a,u8 b,int c,int kz){ int r=a-b-c; u8 v=r; fz(v,r<0,((a^b)&(a^v))>>7,(a&15)-(b&15)-c<0,kz); return v; }
static void push(u8 v){ if(s.sp<RAM0) s.bad_mem++; s.m[s.sp&0x3FFF]=v; s.sp--; if(s.sp<s.sp_min) s.sp_min=s.sp; }
static u8 pop(void){ s.sp++; return s.m[s.sp&0x3FFF]; }
#define P16(i) (s.r[i]|s.r[(i)+1]<<8)
static void S16(int i,u16 v){ s.r[i]=v; s.r[i+1]=v>>8; }
static int is32(u16 o){ return (o&0xFE0F)==0x9000||(o&0xFE0F)==0x9200||(o&0xFE0C)==0x940C; }
static int step(void){                           /* one instruction, returns cycles */
  u16 o=s.fl[s.pc&2047]; s.hits[s.pc&2047]++; u16 pc0=s.pc; s.pc++; int d=(o>>4)&31, q=(o&15)|((o>>5)&16), K=(o&15)|((o>>4)&0xF0), h=16+((o>>4)&15); u8 *r=s.r;
  switch(o>>10){
    case 0: if(o==0) return 1; if((o&0xFF00)==0x0100){ r[((o>>4)&15)*2]=r[(o&15)*2]; r[((o>>4)&15)*2+1]=r[(o&15)*2+1]; return 1; }
      if((o&0xFF00)==0x0200){ int v=(int8_t)r[h]*(int8_t)r[16+(o&15)]; S16(0,v); s.sreg=(s.sreg&~3)|((v>>15)&1)|((u16)v?0:Z); return 2; }
      if((o&0xFF88)==0x0300){ int v=(int8_t)r[16+((o>>4)&7)]*r[16+(o&7)]; S16(0,v); s.sreg=(s.sreg&~3)|((v>>15)&1)|((u16)v?0:Z); return 2; } break;
    case 1: fsub(r[d],r[q],s.sreg&1,1); return 1;
    case 2: r[d]=fsub(r[d],r[q],s.sreg&1,1); return 1;
    case 3: r[d]=fadd(r[d],r[q],0); return 1;
    case 4: if(r[d]==r[q]){ int n=is32(s.fl[s.pc&2047])?2:1; s.pc+=n; return 1+n; } return 1;
    case 5: fsub(r[d],r[q],0,0); return 1;
    case 6: r[d]=fsub(r[d],r[q],0,0); return 1;
    case 7: r[d]=fadd(r[d],r[q],s.sreg&1); return 1;
    case 8: r[d]&=r[q]; flog(r[d]); return 1; case 9: r[d]^=r[q]; flog(r[d]); return 1;
    case 10: r[d]|=r[q]; flog(r[d]); return 1; case 11: r[d]=r[q]; return 1; }
  switch(o>>12){
    case 3: fsub(r[h],K,0,0); return 1; case 4: r[h]=fsub(r[h],K,s.sreg&1,1); return 1; case 5: r[h]=fsub(r[h],K,0,0); return 1;
    case 6: r[h]|=K; flog(r[h]); return 1; case 7: r[h]&=K; flog(r[h]); return 1;
    case 8: case 10:{ int off=(o&7)|((o>>7)&0x18)|((o>>8)&0x20); u16 a=((o&8)?P16(28):P16(30))+off; if(o&0x200){ wr(a,r[d]); return 1; } r[d]=rd(a); return 2; }
    case 11:{ int A=(o&15)|((o>>5)&0x30); if(o&0x800) wr(A,r[d]); else r[d]=rd(A); return 1; }
    case 12: case 13:{ int k=o&0xFFF; if(k&0x800) k-=0x1000; if((o>>12)==13){ u16 p=s.pc; push(p); push(p>>8); } s.pc+=k; return 2; }
    case 14: r[h]=K; return 1;
    case 15: if(!(o&0x0800)){ int k=(o>>3)&127; if(k&64) k-=128; int b=s.sreg>>(o&7)&1; if(b==!(o&0x400)){ s.pc+=k; return 2; } return 1; }
      if(!(o&8)){ int b=o&7; if(!(o&0x400)){ if(o&0x200) s.sreg=(s.sreg&~T_)|((r[d]>>b&1)?T_:0); else r[d]=(r[d]&~(1<<b))|((s.sreg&T_)?1<<b:0); return 1; }
        if((r[d]>>b&1)==((o>>9)&1)){ int n=is32(s.fl[s.pc&2047])?2:1; s.pc+=n; return 1+n; } return 1; } break;
    case 9:
      if((o&0xFC00)==0x9C00){ u16 v=r[d]*r[q]; S16(0,v); s.sreg=(s.sreg&~3)|(v>>15)|(v?0:Z); return 2; }
      if((o&0xFE00)==0x9600){ int i=24+((o>>3)&6),k=(o&15)|((o>>2)&0x30); u16 a=P16(i),v; int sb=o&0x100; v=sb?a-k:a+k; S16(i,v); s.sreg&=0xE0; if(!v)s.sreg|=Z; if(v&0x8000)s.sreg|=N;
        int vv=sb?(a&~v)>>15&1:(~a&v)>>15&1, c=sb?(v&~a)>>15&1:(~v&a)>>15&1; if(vv)s.sreg|=V; if(c)s.sreg|=C; if(((v>>15)^vv)&1)s.sreg|=Sg; return 2; }
      if((o&0xFC00)==0x9800){ int A=(o>>3)&31,b=o&7; switch((o>>8)&3){ case 0: if(A==3||A==0x409)return 1; wr(A,rd(A)&~(1<<b)); return 1; case 2: wr(A,A==3?1<<b:rd(A)|(1<<b)); return 1;
        default: if((rd(A)>>b&1)==((o>>9)&1)){ int n=is32(s.fl[s.pc&2047])?2:1; s.pc+=n; return 1+n; } return 1; } }
      if((o&0xFC00)==0x9000){ int w=o&0x200; u16 a; switch(o&15){
        case 0: a=s.fl[s.pc++&2047]; if(w){ wr(a,r[d]); return 2; } r[d]=rd(a); return 3;
        case 1: case 9:{ int i=(o&8)?28:30; a=P16(i); S16(i,a+1); if(w){ wr(a,r[d]); return 1; } r[d]=rd(a); return 2; }
        case 2: case 10:{ int i=(o&8)?28:30; a=P16(i)-1; S16(i,a); if(w){ wr(a,r[d]); return 1; } r[d]=rd(a); return 2; }
        case 4: case 5: if(!w){ a=P16(30); r[d]=rd(0x8000+a); if(o&1) S16(30,a+1); return 3; } break;
        case 12: a=P16(26); if(w){ wr(a,r[d]); return 1; } r[d]=rd(a); return 2;
        case 13: a=P16(26); S16(26,a+1); if(w){ wr(a,r[d]); return 1; } r[d]=rd(a); return 2;
        case 14: a=P16(26)-1; S16(26,a); if(w){ wr(a,r[d]); return 1; } r[d]=rd(a); return 2;
        case 15: if(w){ push(r[d]); return 1; } r[d]=pop(); return 2; } break; }
      if((o&0xFF8F)==0x9408){ s.sreg|=1<<((o>>4)&7); if(((o>>4)&7)==7) s.noint=1; return 1; }
      if((o&0xFF8F)==0x9488){ s.sreg&=~(1<<((o>>4)&7)); return 1; }
      if((o&0xFE0E)==0x940C){ s.pc=s.fl[s.pc&2047]; return 3; }
      if((o&0xFE0E)==0x940E){ u16 k=s.fl[s.pc++&2047],p=s.pc; push(p); push(p>>8); s.pc=k; return 3; }
      switch(o){ case 0x9508: case 0x9518:{ u8 hi=pop(),lo=pop(); s.pc=hi<<8|lo; if(o==0x9518){ s.inisr=0; s.noint=1; } return 4; }
        case 0x9588: if(s.m[0x50]&1){ s.slp=(int[]){IDLE,STDBY,PDOWN,PDOWN}[(s.m[0x50]>>1)&3]; } return 1;
        case 0x95A8: s.wdt_c=0; return 1; case 0x9409: s.pc=P16(30); return 2; case 0x9509:{ u16 p=s.pc; push(p); push(p>>8); s.pc=P16(30); return 2; }
        case 0x95C8: r[0]=rd(0x8000+P16(30)); return 3; }
      if((o&0xFE00)==0x9400){ u8 a=r[d],v; int c; switch(o&15){
        case 0: v=~a; r[d]=v; flog(v); s.sreg|=C; return 1; case 1: r[d]=fsub(0,a,0,0); return 1; case 2: r[d]=a<<4|a>>4; return 1;
        case 3: v=a+1; r[d]=v; c=s.sreg&(0xC0|Hf|C); if(!v)c|=Z; if(v&0x80)c|=N; if(v==0x80)c|=V; if(!!(c&N)^!!(c&V))c|=Sg; s.sreg=c; return 1;
        case 10: v=a-1; r[d]=v; c=s.sreg&(0xC0|Hf|C); if(!v)c|=Z; if(v&0x80)c|=N; if(v==0x7F)c|=V; if(!!(c&N)^!!(c&V))c|=Sg; s.sreg=c; return 1;
        case 5: case 6: case 7: v=a>>1; if((o&15)==5) v|=a&0x80; if((o&15)==7) v|=(s.sreg&1)<<7; r[d]=v; c=s.sreg&(0xC0|Hf); if(a&1)c|=C; if(!v)c|=Z; if(v&0x80)c|=N; if(!!(c&N)^!!(c&C))c|=V; if(!!(c&N)^!!(c&V))c|=Sg; s.sreg=c; return 1; } } }
  s.bad_op++; s.bad_pc=pc0; return 1; }
static int pending(void){                        /* vector number or 0, lowest number first */
  if(s.m[0x409]){ for(int n=0;n<8;n++) if((s.m[0x409]>>n&1)) return 3; }
  if(s.m[0x142]&s.m[0x143]&3) return 6; if(s.m[0x152]&s.m[0x153]&1) return 7; if(s.m[0xA0A]&s.m[0xA0B]) return 8; return 0; }
void sim_run(u64 until){
  while(s.t<until){
    int v=pending();
    if(s.slp){
      if(!(v&&(s.sreg&0x80))){              /* sleep until something can happen */
        u64 w=s.next32; if(s.ie<s.ne&&s.rf_pow&&(s.m[0x411]&7)!=4&&s.edge[s.ie]<w&&s.edge[s.ie]>s.t) w=s.edge[s.ie]; if(s.adc_on&&s.adc_done<w&&s.adc_done>s.t) w=s.adc_done;
        u64 pp=clkper(); u64 c=(w-s.t+pp-1)/pp; if(!c)c=1; adv(c); continue; }
      int was=s.slp; s.slp=RUN; adv(was==IDLE?1:2); }
    if(v&&(s.sreg&0x80)&&!s.inisr&&!s.noint&&s.ccp_n<=1){ push(s.pc); push(s.pc>>8); s.pc=v; s.inisr=1; adv(3); continue; }
    if(s.noint) s.noint--;
    int c=step(); if(s.ccp_n) s.ccp_n--;
    double mhz=1e6/clkper(), u=s.vdd, lim=u>=4.5?20:u>=2.7?10+(u-2.7)*10/1.8:5+(u-1.8)*5/.9; if(mhz>lim) s.overclock++;   /* safe area from the datasheet */
    adv(c); } }
int sim_init(const u8*bin,int n,double e20,double e32){
  memset(&s,0,sizeof s); memset(s.fl,0xFF,sizeof s.fl); memcpy(s.fl,bin,n); memset(s.ee,0xFF,128);
  for(int i=0;i<256;i++) s.m[RAM0+i]=rand();
  s.p20=(u64)(50000*(1+e20)); s.p32=(u64)(30517578*(1+e32)); s.next32=s.p32; s.vdd=3.3; s.vref=1.1; s.sp_min=0x3FFF; s.pend_clk=-1;
  s.m[0x1103]=0x31; s.m[0x1108]=0x77; do_reset(1); return 0; }
void sim_power(void){ for(int i=0;i<256;i++) s.m[RAM0+i]=rand(); s.m[0x40]=0; do_reset(1); }
void sim_set(double vdd,int dock){ s.vdd=vdd; s.ext_dock=dock; pins(); }
void sim_edges(const u64*e,u32 n){ s.edge=e; s.ne=n; s.ie=0; s.env=0; }
void sim_trace(float*b,u32 n,u64 step){ s.lt=b; s.clt=n; s.nlt=0; s.lt_step=step; s.lt_next=s.t+step; slot=0; }
u32 sim_traced(void){ return s.nlt; }
u8 sim_peek(u16 a){ return a>=0x1400&&a<0x1480?s.ee[a-0x1400]:s.m[a&0x3FFF]; }
void sim_poke(u16 a,u8 v){ if(a>=0x1400&&a<0x1480) s.ee[a-0x1400]=v; else s.m[a&0x3FFF]=v; }
u64 sim_time(void){ return s.t; }
u32 sim_hits(int w){ return s.hits[w]; }
void sim_clear(void){ memset(s.q,0,sizeof s.q); s.led_hi=0; memset(s.tm,0,sizeof s.tm); s.tm_fast=s.t_rf=0; s.ovf_n=0; s.led_max_on=0; memset(s.hits,0,sizeof s.hits); }
void sim_stats(double*o){ o[0]=s.q[0]; o[1]=s.q[1]; o[2]=s.led_hi; o[3]=s.tm[0]; o[4]=s.tm[1]; o[5]=s.tm[2]; o[6]=s.tm[3]; o[7]=s.tm_fast; o[8]=s.t_rf; o[9]=s.sp_min; o[10]=s.wd_resets; o[11]=s.bad_op; o[12]=s.bad_mem; o[13]=s.ccp_fail; o[14]=s.overclock; o[15]=s.ovf_n; o[16]=s.bad_pc; o[17]=s.bad_addr; o[18]=s.slp; o[19]=s.led_max_on; }
static u16 hang_pc,hang_op;
void sim_unhang(void){ s.fl[hang_pc]=hang_op; }
void sim_hang(void){ hang_pc=s.pc&2047; hang_op=s.fl[hang_pc]; s.fl[hang_pc]=0xCFFF; s.m[0x142]=0; s.m[0x152]=0; s.sreg&=0x7F; s.slp=RUN; }
int sim_led(void){ return s.tcmp; }
