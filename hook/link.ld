ENTRY(entry_stub)
SECTIONS {
  . = 0x02008400;
  .text : { *(.text.start) *(.text*) *(.rodata*) }
  .data : { *(.data*) }
  __image_end = .;
  .bss (NOLOAD) : { *(.bss*) *(COMMON) }
  __bss_end = .;
}
