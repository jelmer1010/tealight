MEMORY { flash (rx) : ORIGIN = 0, LENGTH = 4K  ram (rw) : ORIGIN = 0x803F00, LENGTH = 256 }
SECTIONS {
  .text : { KEEP(*(.vectors)) *(.text.init) *(.text .text.*) . = ALIGN(2); } > flash
  .data : { __data_start = . & 0xFFFF; *(.data .data.* .rodata .rodata.*) __data_end = . & 0xFFFF; } > ram AT> flash
  __data_load = LOADADDR(.data) + 0x8000;
  .bss (NOLOAD) : { __bss_start = . & 0xFFFF; *(.bss .bss.* COMMON) __bss_end = . & 0xFFFF; } > ram
  .noinit (NOLOAD) : { *(.noinit .noinit.*) } > ram
  __stack = 0x3FFF;
  /DISCARD/ : { *(.comment) *(.note*) }
}
