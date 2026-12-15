    .syntax unified
    .arm
    .section .text.start, "ax"
    .global entry_stub
@ Patched program entry (word at 0x02000008 points here).
entry_stub:
    push    {r0-r3, lr}
    ldr     ip, =hook_init
    mov     lr, pc
    bx      ip
    pop     {r0-r3, lr}
    ldr     r1, =0x020001e1          @ original THUMB main
    bx      r1

    .global api_stub
@ Replacement for the e-Reader API vector at [0x030075FC].
@ Codes we don't care about are tail-called untouched (stack args preserved).
api_stub:
    sub     ip, r0, #0x200
    cmp     ip, #0x99
    cmpne   ip, #0x90
    cmpne   ip, #0x9a
    cmpne   ip, #0xc2
    cmpne   ip, #0xdd
    beq     1f
    ldr     ip, =g_orig_api
    ldr     ip, [ip]
    bx      ip
1:  ldr     ip, =hook_api
    bx      ip
    .ltorg
