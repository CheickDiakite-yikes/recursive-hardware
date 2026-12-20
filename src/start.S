.section .text.start
.globl _start
_start:
  lui sp, 8
  call main
1: j 1b
