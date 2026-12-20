	.file	"dwconv_simd_asm.c"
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
	lui	t0,%hi(.LANCHOR0)
	lui	t1,%hi(input)
	addi	sp,sp,-16
	addi	t0,t0,%lo(.LANCHOR0)
	addi	t1,t1,%lo(input)
	li	a0,1103515648
	li	a1,12288
	sw	s0,12(sp)
	sw	s1,8(sp)
	sw	s2,4(sp)
	mv	a6,t0
	mv	t2,t0
	addi	a7,t1,272
	addi	a0,a0,-403
	addi	a1,a1,57
	li	t6,0
	li	a4,1
	li	t5,3
	li	s0,128
.L2:
	addi	a2,a7,-256
.L8:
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
	bne	a2,a3,.L3
	addi	a2,a2,16
	bne	a7,a2,.L8
	mv	t3,t2
	li	t4,0
.L4:
	li	a3,0
.L5:
	mul	a4,a4,a0
	add	a2,t3,a3
	addi	a3,a3,1
	add	a4,a4,a1
	srli	a5,a4,16
	andi	a5,a5,255
	addi	a5,a5,-128
	srai	a5,a5,3
	sb	a5,0(a2)
	bne	a3,t5,.L5
	addi	t4,t4,1
	addi	t3,t3,3
	bne	t4,a3,.L4
	addi	t6,t6,16
	addi	t2,t2,9
	addi	a7,a7,256
	bne	t6,s0,.L2
	lui	a5,%hi(rng_state)
	sw	a4,%lo(rng_state)(a5)
	li	a5,268435456
	li	a4,1
	sw	a4,4(a5)
	addi	t1,t1,224
	addi	t0,t0,72
	li	s0,0
	li	t2,16711680
	li	a0,14
	li	s1,128
.L10:
	lb	a5,1(a6)
	lb	a3,2(a6)
	lb	a1,5(a6)
	lbu	a7,4(a6)
	lb	a2,8(a6)
	lbu	a4,7(a6)
	lbu	t5,0(a6)
	lbu	t4,3(a6)
	lbu	t3,6(a6)
	andi	a5,a5,255
	slli	a5,a5,8
	slli	a3,a3,16
	slli	a1,a1,16
	slli	a7,a7,8
	slli	a2,a2,16
	slli	a4,a4,8
	or	a5,a5,t5
	or	a7,a7,t4
	and	a3,a3,t2
	and	a1,a1,t2
	and	a2,a2,t2
	or	a4,a4,t3
	or	a3,a5,a3
	or	a1,a1,a7
	or	a2,a2,a4
	mv	a5,t0
	addi	a7,t1,-224
.L9:
	mv	a4,a7
 #APP
# 78 "sw/dwconv_simd_asm.c" 1
	.option push
.balign 4
.option norvc
.insn i 0x2b, 0x4, x14, a0, 11
.option rvc
.insn i 0x0b, 0x2, t3, a4, 1
lw t4,16-1(a4)
 lw t5,2*16-1(a4)
.insn r 0x7b, 0x1, 0x48, t3, t3, a3
.insn r 0x7b, 0x1, 0x48, t4, t4, a1
.insn r 0x7b, 0x1, 0x48, t5, t5, a2
add t3,t3,t4
 add t3,t3,t5
srai t3,t3,7
.option norvc
.insn r 0x2b, 0x3, 0x38, t3, t3, x8
.insn s 0x2b, 0x0, t3, 1(a5)
.option pop

# 0 "" 2
 #NO_APP
	addi	a7,a7,16
	bne	t1,a7,.L9
	addi	s0,s0,16
	addi	a6,a6,9
	addi	t0,t0,196
	addi	t1,t1,256
	bne	s0,s1,.L10
	li	a5,268435456
	li	a4,1
	lui	a7,%hi(.LANCHOR0+86)
	lui	a6,%hi(.LANCHOR0+282)
	sw	a4,8(a5)
	addi	a7,a7,%lo(.LANCHOR0+86)
	addi	a6,a6,%lo(.LANCHOR0+282)
	li	a1,0
	li	a0,0
	li	t1,1568
.L11:
	add	a3,a7,a1
	add	a2,a6,a1
.L15:
	addi	a5,a3,-14
.L12:
	lb	a4,0(a5)
	addi	a5,a5,1
	add	a0,a0,a4
	bne	a3,a5,.L12
	addi	a3,a3,14
	bne	a3,a2,.L15
	addi	a1,a1,196
	bne	a1,t1,.L11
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
	.type	weight, @object
	.size	weight, 72
weight:
	.zero	72
	.type	output, @object
	.size	output, 1568
output:
	.zero	1568
	.type	input, @object
	.size	input, 2048
input:
	.zero	2048
	.section	.sbss,"aw",@nobits
	.align	2
	.type	rng_state, @object
	.size	rng_state, 4
rng_state:
	.zero	4
	.ident	"GCC: () 16.1.0"
	.section	.note.GNU-stack,"",@progbits
