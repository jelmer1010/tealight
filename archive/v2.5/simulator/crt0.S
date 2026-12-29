; Startup code for the clang test build only. avr-gcc brings its own.
#define SPL 0x3D
#define SPH 0x3E
#define SREG 0x3F
.section .vectors,"ax",@progbits
.global __vectors
__vectors:
    rjmp __init
.macro vec n
    .weak __vector_\n
    .set __vector_\n, __bad_interrupt
    rjmp __vector_\n
.endm
.irp n,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25
    vec \n
.endr
.section .text.init,"ax",@progbits
__init:
    eor r1, r1
    out SREG, r1
    ldi r28, lo8(__stack)
    ldi r29, hi8(__stack)
    out SPL, r28
    out SPH, r29
    ldi r26, lo8(__data_start)
    ldi r27, hi8(__data_start)
    ldi r30, lo8(__data_load)
    ldi r31, hi8(__data_load)
    ldi r18, hi8(__data_end)
    rjmp 2f
1:  ld r0, Z+
    st X+, r0
2:  cpi r26, lo8(__data_end)
    cpc r27, r18
    brne 1b
    ldi r18, hi8(__bss_end)
    ldi r26, lo8(__bss_start)
    ldi r27, hi8(__bss_start)
    rjmp 4f
3:  st X+, r1
4:  cpi r26, lo8(__bss_end)
    cpc r27, r18
    brne 3b
    rcall main
__bad_interrupt:
    rjmp __vectors
