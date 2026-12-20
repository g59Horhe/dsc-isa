	.file	"pwconv_simd_asm.c"
	.option nopic
	.attribute arch, "rv32i2p1_m2p0_c2p0_zmmul1p0_zca1p0"
	.attribute unaligned_access, 0
	.attribute stack_align, 16
	.text
	.section	.text.startup,"ax",@progbits
	.align	1
	.globl	main
	.type	main, @function
main:
	lui	a1,%hi(.LANCHOR0)
	addi	a7,a1,%lo(.LANCHOR0)
	addi	sp,sp,-16
	li	a0,1103515648
	li	a1,12288
	sw	s0,12(sp)
	sw	s1,8(sp)
	sw	s2,4(sp)
	mv	a6,a7
	addi	a2,a7,16
	addi	t1,a7,1040
	addi	a0,a0,-403
	addi	a1,a1,57
	li	a4,1
.L2:
	addi	a3,a2,-16
.L3:
	mul	a4,a4,a0
	addi	a3,a3,1
	add	a4,a4,a1
	srli	a5,a4,16
	andi	a5,a5,255
	addi	a5,a5,-128
	srai	a5,a5,2
	sb	a5,-1(a3)
	bne	a3,a2,.L3
	addi	a2,a3,16
	bne	a2,t1,.L2
	li	a0,1103515648
	li	a1,12288
	addi	a0,a0,-403
	addi	a1,a1,57
	addi	a2,a7,1040
	addi	t1,a7,1296
.L4:
	addi	a3,a2,-16
.L5:
	mul	a4,a4,a0
	addi	a3,a3,1
	add	a4,a4,a1
	srli	a5,a4,16
	andi	a5,a5,255
	addi	a5,a5,-128
	srai	a5,a5,3
	sb	a5,-1(a3)
	bne	a2,a3,.L5
	addi	a2,a2,16
	bne	a2,t1,.L4
	lui	a5,%hi(rng_state)
	sw	a4,%lo(rng_state)(a5)
	addi	a0,a7,1280
	li	a5,268435456
	li	a4,1
	sw	a4,4(a5)
	addi	a1,a7,1024
	mv	a2,a0
	li	a3,16
.L7:
	mv	a5,a1
	mv	a4,a2
 #APP
# 72 "sw/pwconv_simd_asm.c" 1
	.option push
.balign 4
.option norvc
lw t2,0(a6)
lw s0,4(a6)
lw s1,8(a6)
lw s2,12(a6)
.insn i 0x2b, 0x4, x14, a3, 12
.option rvc
.insn i 0x0b, 0x2, t4, a5, 4
.insn i 0x0b, 0x2, t5, a5, 4
.insn i 0x0b, 0x2, t6, a5, 4
.insn i 0x0b, 0x2, t0, a5, 4
.insn r 0x7b, 0x1, 0x48, a7, t2, t4
.insn r 0x7b, 0x1, 0x54, a7, s0, t5
.insn r 0x7b, 0x1, 0x54, a7, s1, t6
.insn r 0x7b, 0x1, 0x54, a7, s2, t0
srai a7,a7,7
.option norvc
.insn r 0x2b, 0x3, 0x38, a7, a7, x8
.insn s 0x2b, 0x0, a7, 1(a4)
.option pop

# 0 "" 2
 #NO_APP
	addi	a6,a6,16
	addi	a2,a2,16
	bne	a1,a6,.L7
	li	a5,268435456
	li	a4,1
	addi	a3,a0,16
	addi	a2,a0,1040
	sw	a4,8(a5)
	li	a0,0
.L8:
	addi	a5,a3,-16
.L9:
	lb	a4,0(a5)
	addi	a5,a5,1
	add	a0,a0,a4
	bne	a3,a5,.L9
	addi	a3,a3,16
	bne	a2,a3,.L8
	lw	s0,12(sp)
	slli	a0,a0,16
	lw	s1,8(sp)
	lw	s2,4(sp)
	srli	a0,a0,16
	addi	sp,sp,16
	jr	ra
	.size	main, .-main
	.bss
	.align	2
	.set	.LANCHOR0,. + 0
	.type	input, @object
	.size	input, 1024
input:
	.zero	1024
	.type	weight, @object
	.size	weight, 256
weight:
	.zero	256
	.type	output, @object
	.size	output, 1024
output:
	.zero	1024
	.section	.sbss,"aw",@nobits
	.align	2
	.type	rng_state, @object
	.size	rng_state, 4
rng_state:
	.zero	4
	.ident	"GCC: () 16.1.0"
	.section	.note.GNU-stack,"",@progbits
