	.file	"dwconv_asm.c"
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
	lui	t6,%hi(.LANCHOR0)
	addi	sp,sp,-80
	addi	t6,t6,%lo(.LANCHOR0)
	lui	a6,%hi(input+272)
	li	a0,1103515648
	li	a1,12288
	sw	s0,76(sp)
	sw	s1,72(sp)
	sw	s2,68(sp)
	sw	s3,64(sp)
	sw	s4,60(sp)
	sw	s5,56(sp)
	sw	s6,52(sp)
	sw	s7,48(sp)
	sw	s8,44(sp)
	sw	s9,40(sp)
	sw	s10,36(sp)
	sw	s11,32(sp)
	mv	s0,t6
	mv	t5,t6
	addi	a6,a6,%lo(input+272)
	addi	a0,a0,-403
	addi	a1,a1,57
	li	t4,0
	li	a4,1
	li	t3,3
	li	t0,128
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
	bne	a2,a6,.L8
	mv	a7,t5
	li	t1,0
.L4:
	li	a3,0
.L5:
	mul	a4,a4,a0
	add	a2,a7,a3
	addi	a3,a3,1
	add	a4,a4,a1
	srli	a5,a4,16
	andi	a5,a5,255
	addi	a5,a5,-128
	srai	a5,a5,3
	sb	a5,0(a2)
	bne	a3,t3,.L5
	addi	t1,t1,1
	addi	a7,a7,3
	bne	t1,a3,.L4
	addi	t4,t4,16
	addi	t5,t5,9
	addi	a6,a6,256
	bne	t4,t0,.L2
	lui	a5,%hi(rng_state)
	sw	a4,%lo(rng_state)(a5)
	li	a5,268435456
	li	a4,1
	sw	a4,4(a5)
	lui	a4,%hi(input-224)
	li	a5,4096
	addi	a4,a4,%lo(input-224)
	addi	a5,a5,-1824
	addi	s1,t6,72
	sw	a4,24(sp)
	sw	a5,28(sp)
	li	s8,4
	li	s6,224
.L11:
	lw	a4,24(sp)
	addi	s9,s6,-224
	lb	t5,0(s0)
	lb	t4,1(s0)
	lb	t3,2(s0)
	lb	t1,3(s0)
	lb	a7,4(s0)
	lb	a6,5(s0)
	lb	a0,6(s0)
	lb	a1,7(s0)
	lb	s10,8(s0)
	mv	a5,s1
	add	t6,a4,s6
	sw	s1,16(sp)
	sw	s6,12(sp)
	sw	s0,20(sp)
	sw	s9,8(sp)
	j	.L10
.L27:
	addi	a3,s9,16
	sw	s4,12(sp)
	sw	a3,8(sp)
	addi	a5,a5,2
	addi	t6,t6,16
	beq	s4,a3,.L26
.L10:
	addi	a2,t6,2
	addi	a3,t6,18
	addi	a4,t6,34
 #APP
# 152 "sw/dwconv_asm.c" 1
	.option push
.balign 4
.option norvc
lb t2,-2(a2)
 lb s0,-1(a2)
 lb s2,-2(a3)
 lb s3,-1(a3)
lb s5,-2(a4)
 lb s6,-1(a4)
.insn i 0x2b, 0x4, x14, s8, 58
.option rvc
.insn i 0x0b, 0x0, s1, a2, 1
.insn i 0x0b, 0x0, s9, a3, 1
.insn i 0x0b, 0x0, s11, a4, 1
mul s7,t2,t5
 mul s4,s0,t4
 add s7,s7,s4
mul s4,s1,t3
 add s7,s7,s4
mul s4,s2,t1
 add s7,s7,s4
 mul s4,s3,a7
 add s7,s7,s4
mul s4,s9,a6
 add s7,s7,s4
mul s4,s5,a0
 add s7,s7,s4
 mul s4,s6,a1
 add s7,s7,s4
mul s4,s11,s10
 add s7,s7,s4
srai s7,s7,7
.insn r 0x2b, 0x3, 0x38, s7, s7, x8
.insn s 0x2b, 0x0, s7, 1(a5)
.insn i 0x0b, 0x0, t2, a2, 1
.insn i 0x0b, 0x0, s2, a3, 1
.insn i 0x0b, 0x0, s5, a4, 1
mul s7,s0,t5
 mul s4,s1,t4
 add s7,s7,s4
mul s4,t2,t3
 add s7,s7,s4
mul s4,s3,t1
 add s7,s7,s4
 mul s4,s9,a7
 add s7,s7,s4
mul s4,s2,a6
 add s7,s7,s4
mul s4,s6,a0
 add s7,s7,s4
 mul s4,s11,a1
 add s7,s7,s4
mul s4,s5,s10
 add s7,s7,s4
srai s7,s7,7
.insn r 0x2b, 0x3, 0x38, s7, s7, x8
.insn s 0x2b, 0x0, s7, 1(a5)
.insn i 0x0b, 0x0, s0, a2, 1
.insn i 0x0b, 0x0, s3, a3, 1
.insn i 0x0b, 0x0, s6, a4, 1
mul s7,s1,t5
 mul s4,t2,t4
 add s7,s7,s4
mul s4,s0,t3
 add s7,s7,s4
mul s4,s9,t1
 add s7,s7,s4
 mul s4,s2,a7
 add s7,s7,s4
mul s4,s3,a6
 add s7,s7,s4
mul s4,s11,a0
 add s7,s7,s4
 mul s4,s5,a1
 add s7,s7,s4
mul s4,s6,s10
 add s7,s7,s4
srai s7,s7,7
.option norvc
.insn r 0x2b, 0x3, 0x38, s7, s7, x8
.insn s 0x2b, 0x0, s7, 1(a5)
.option pop

# 0 "" 2
 #NO_APP
	lw	s4,12(sp)
	lw	s9,8(sp)
	li	a3,12
.L9:
	add	a2,t6,a3
	lb	a4,0(a2)
	lb	s0,1(a2)
	lb	t0,2(a2)
	mul	a4,a4,t5
	lb	t2,16(a2)
	lb	s2,17(a2)
	lb	s1,18(a2)
	mul	s0,s0,t4
	mul	t0,t0,t3
	add	a4,a4,s0
	lb	s0,32(a2)
	mul	t2,t2,t1
	add	a4,a4,t0
	lb	t0,33(a2)
	lb	a2,34(a2)
	mul	s2,s2,a7
	add	a4,a4,t2
	add	t2,a5,a3
	mul	s1,s1,a6
	add	a4,a4,s2
	mul	s0,s0,a0
	add	a4,a4,s1
	mul	t0,t0,a1
	add	a4,a4,s0
	mul	a2,a2,s10
	add	a4,a4,t0
	add	a4,a4,a2
 #APP
# 277 "sw/requant.h" 1
	srai a4,a4,7
.insn r 0x2b, 0x3, 0x38, a4, a4, x8

# 0 "" 2
 #NO_APP
	sb	a4,-12(t2)
	li	a4,13
	beq	a3,a4,.L27
	li	a3,13
	j	.L9
.L26:
	lw	s1,16(sp)
	lw	s0,20(sp)
	lw	a5,28(sp)
	addi	s6,s4,256
	addi	s0,s0,9
	addi	s1,s1,196
	bne	s6,a5,.L11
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
.L12:
	add	a3,a7,a1
	add	a2,a6,a1
.L16:
	addi	a5,a3,-14
.L13:
	lb	a4,0(a5)
	addi	a5,a5,1
	add	a0,a0,a4
	bne	a3,a5,.L13
	addi	a3,a3,14
	bne	a2,a3,.L16
	addi	a1,a1,196
	bne	a1,t1,.L12
	lw	s0,76(sp)
	slli	a0,a0,16
	lw	s1,72(sp)
	lw	s2,68(sp)
	lw	s3,64(sp)
	lw	s4,60(sp)
	lw	s5,56(sp)
	lw	s6,52(sp)
	lw	s7,48(sp)
	lw	s8,44(sp)
	lw	s9,40(sp)
	lw	s10,36(sp)
	lw	s11,32(sp)
	srli	a0,a0,16
	addi	sp,sp,80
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
