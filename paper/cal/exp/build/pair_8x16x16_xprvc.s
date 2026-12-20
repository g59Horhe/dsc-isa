	.file	"dwconv_simd_pair_asm.c"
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
	addi	sp,sp,-32
	sw	s1,24(sp)
	lui	t5,%hi(input)
	lui	s1,%hi(.LANCHOR0)
	addi	s1,s1,%lo(.LANCHOR0)
	addi	t5,t5,%lo(input)
	li	a0,1103515648
	li	a1,12288
	sw	s0,28(sp)
	sw	s2,20(sp)
	sw	s3,16(sp)
	sw	s4,12(sp)
	sw	s5,8(sp)
	sw	s6,4(sp)
	sw	s7,0(sp)
	mv	a7,s1
	mv	t0,s1
	addi	a6,t5,272
	addi	a0,a0,-403
	addi	a1,a1,57
	li	t6,0
	li	a4,1
	li	t4,3
	li	t2,128
.L2:
	addi	a2,a6,-256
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
	bne	a6,a2,.L8
	mv	t1,t0
	li	t3,0
.L4:
	li	a3,0
.L5:
	mul	a4,a4,a0
	add	a2,t1,a3
	addi	a3,a3,1
	add	a4,a4,a1
	srli	a5,a4,16
	andi	a5,a5,255
	addi	a5,a5,-128
	srai	a5,a5,3
	sb	a5,0(a2)
	bne	a3,t4,.L5
	addi	t3,t3,1
	addi	t1,t1,3
	bne	t3,a3,.L4
	addi	t6,t6,16
	addi	t0,t0,9
	addi	a6,a6,256
	bne	t6,t2,.L2
	lui	a5,%hi(rng_state)
	sw	a4,%lo(rng_state)(a5)
	li	a5,268435456
	li	a4,1
	sw	a4,4(a5)
	addi	t5,t5,224
	addi	s1,s1,72
	li	s3,0
	li	s2,16711680
	li	t3,7
	li	s4,128
.L10:
	lb	a5,1(a7)
	lb	a3,2(a7)
	lb	a1,5(a7)
	lbu	a0,4(a7)
	lb	a2,8(a7)
	lbu	a4,7(a7)
	lbu	t4,0(a7)
	lbu	t1,3(a7)
	lbu	a6,6(a7)
	andi	a5,a5,255
	slli	a5,a5,8
	slli	a3,a3,16
	slli	a1,a1,16
	slli	a0,a0,8
	slli	a2,a2,16
	slli	a4,a4,8
	or	a5,a5,t4
	or	a0,a0,t1
	or	a4,a4,a6
	and	a3,a3,s2
	and	a1,a1,s2
	and	a2,a2,s2
	or	a3,a5,a3
	or	a1,a1,a0
	or	a2,a2,a4
	slli	t1,a3,8
	slli	a6,a1,8
	slli	a0,a2,8
	mv	a5,s1
	addi	t4,t5,-224
.L9:
	mv	a4,t4
 #APP
# 97 "sw/dwconv_simd_pair_asm.c" 1
	.option push
.balign 4
.option norvc
.insn i 0x2b, 0x4, x14, t3, 16
.option rvc
.insn i 0x0b, 0x2, t6, a4, 2
lw t0,16-2(a4)
 lw t2,2*16-2(a4)
.insn r 0x7b, 0x1, 0x48, s0, t6, a3
.insn r 0x7b, 0x1, 0x48, s5, t6, t1
.insn r 0x7b, 0x1, 0x54, s0, t0, a1
.insn r 0x7b, 0x1, 0x54, s5, t0, a6
.insn r 0x7b, 0x1, 0x54, s0, t2, a2
.insn r 0x7b, 0x1, 0x54, s5, t2, a0
.option norvc
srai s0,s0,7
.option rvc
.insn r 0x2b, 0x3, 0x38, s0, s0, x8
srai s5,s5,7
.insn r 0x2b, 0x3, 0x38, s5, s5, x8
.option norvc
.insn s 0x2b, 0x0, s0, 1(a5)
.insn s 0x2b, 0x0, s5, 1(a5)
.option pop

# 0 "" 2
 #NO_APP
	addi	t4,t4,16
	bne	t5,t4,.L9
	addi	s3,s3,16
	addi	a7,a7,9
	addi	s1,s1,196
	addi	t5,t5,256
	bne	s3,s4,.L10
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
	lw	s0,28(sp)
	slli	a0,a0,16
	lw	s1,24(sp)
	lw	s2,20(sp)
	lw	s3,16(sp)
	lw	s4,12(sp)
	lw	s5,8(sp)
	lw	s6,4(sp)
	lw	s7,0(sp)
	srli	a0,a0,16
	addi	sp,sp,32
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
