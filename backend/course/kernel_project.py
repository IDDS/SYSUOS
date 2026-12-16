"""The only student-controlled data crossing the runner boundary is a map of text files."""
import re

START = {
    "main.c": r'''// 从这里开始，试着修改串口输出，再启动自己的内核。
static void putchar_uart(char c) {
    volatile unsigned char *uart = (volatile unsigned char *)0x10000000UL;
    while ((uart[5] & 0x20) == 0) {}
    uart[0] = c;
}

void kernel_main(void) {
    const char *s = "Hello, MyOS!\n";
    while (*s) putchar_uart(*s++);

    // QEMU virt 测试设备。写入成功标志，结束本轮运行。
    *(volatile unsigned int *)0x100000UL = 0x5555;
    for (;;) {}
}
''',
    "boot.S": '''.section .text.boot
.globl _start
_start:
    la sp, stack_top
    call kernel_main
1:  j 1b
''',
    "link.ld": '''OUTPUT_ARCH(riscv)
ENTRY(_start)
SECTIONS {
    . = 0x80000000;
    .text : { KEEP(*(.text.boot)) *(.text .text.*) }
    .rodata : { *(.rodata .rodata.* .srodata .srodata.*) }
    .data : { *(.data .data.* .sdata .sdata.*) }
    .bss : { *(.bss .bss.* .sbss .sbss.*) *(COMMON) }
    . = ALIGN(16);
    . += 16384;
    stack_top = .;
}
''',
}


def validate(files):
    if type(files) is not dict or not START.keys() <= files.keys() or len(files) > 16:
        raise ValueError("请保留三个初始文件，项目最多 16 个文件。")
    size = 0
    for name, text in files.items():
        if name != "link.ld" and not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,39}\.(?:c|h|S)", name):
            raise ValueError("仅支持英文开头的单层 .c、.h、.S 文件名和 link.ld。")
        if not isinstance(text, str) or "\0" in text or len(text) > 24000:
            raise ValueError("单文件最多 24000 个文本字符。")
        size += len(text.encode())
    if size > 65536:
        raise ValueError("项目源码总量不能超过 64 KiB。")
