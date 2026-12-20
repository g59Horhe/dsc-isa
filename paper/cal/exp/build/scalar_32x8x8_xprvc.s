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
	lui	t2,%hi(.LANCHOR0)
	lui	t0,%hi(input)
	addi	sp,sp,-64
	addi	t2,t2,%lo(.LANCHOR0)
	addi	t0,t0,%lo(input)
	li	a6,1103515648
	li	a0,12288
	sw	s0,60(sp)
	sw	s1,56(sp)
	sw	s2,52(sp)
	sw	s3,48(sp)
	sw	s4,44(sp)
	sw	s5,40(sp)
	sw	s6,36(sp)
	sw	s7,32(sp)
	sw	s8,28(sp)
	sw	s9,24(sp)
	sw	s10,20(sp)
	sw	s11,16(sp)
	mv	a2,t2
	mv	t6,t2
	addi	t1,t0,72
	addi	a6,a6,-403
	addi	a0,a0,57
	li	t5,0
	li	a4,1
	li	t4,3
	li	s0,288
.L2:
	addi	a1,t1,-64
.L8:
	addi	a3,a1,-8
.L3:
	mul	a4,a4,a6
	addi	a3,a3,1
	add	a4,a4,a0
	srli	a5,a4,16
	andi	a5,a5,255
	addi	a5,a5,-128
	srai	a5,a5,2
	sb	a5,-1(a3)
	bne	a1,a3,.L3
	addi	a1,a1,8
	bne	a1,t1,.L8
	mv	a7,t6
	li	t3,0
.L4:
	li	a3,0
.L5:
	mul	a4,a4,a6
	add	a1,a7,a3
	addi	a3,a3,1
	add	a4,a4,a0
	srli	a5,a4,16
	andi	a5,a5,255
	addi	a5,a5,-128
	srai	a5,a5,3
	sb	a5,0(a1)
	bne	a3,t4,.L5
	addi	t3,t3,1
	addi	a7,a7,3
	bne	t3,a3,.L4
	addi	t5,t5,9
	addi	t6,t6,9
	addi	t1,t1,64
	bne	t5,s0,.L2
	addi	a1,t2,288
	sw	a1,12(sp)
	lui	a3,%hi(rng_state)
	lw	t2,12(sp)
	sw	a4,%lo(rng_state)(a3)
	li	a5,268435456
	li	a4,1
	addi	s11,t0,50
	sw	a4,4(a5)
	li	s0,2
.L10:
	lb	t5,0(a2)
	lb	t4,1(a2)
	lb	t3,2(a2)
	lb	t1,3(a2)
	lb	a7,4(a2)
	lb	a6,5(a2)
	lb	a0,6(a2)
	lb	s1,7(a2)
	lb	t0,8(a2)
	mv	a5,t2
	addi	t6,s11,-48
	mv	a1,t5
	sw	s11,0(sp)
	sw	t2,4(sp)
	sw	a2,8(sp)
.L9:
	mv	a4,t6
	addi	a3,t6,16
	addi	t6,t6,8
	mv	a2,t6
 #APP
# 152 "sw/dwconv_asm.c" 1
	.option push
.balign 4
.option norvc
lb s2,-2(a4)
 lb s3,-1(a4)
 lb s5,-2(a2)
 lb s6,-1(a2)
lb s8,-2(a3)
 lb s9,-1(a3)
.insn i 0x2b, 0x4, x14, s0, 58
.option rvc
.insn i 0x0b, 0x0, s4, a4, 1
.insn i 0x0b, 0x0, s7, a2, 1
.insn i 0x0b, 0x0, s10, a3, 1
mul s11,s2,a1
 mul t5,s3,t4
 add s11,s11,t5
mul t5,s4,t3
 add s11,s11,t5
mul t5,s5,t1
 add s11,s11,t5
 mul t5,s6,a7
 add s11,s11,t5
mul t5,s7,a6
 add s11,s11,t5
mul t5,s8,a0
 add s11,s11,t5
 mul t5,s9,s1
 add s11,s11,t5
mul t5,s10,t0
 add s11,s11,t5
srai s11,s11,7
.insn r 0x2b, 0x3, 0x38, s11, s11, x8
.insn s 0x2b, 0x0, s11, 1(a5)
.insn i 0x0b, 0x0, s2, a4, 1
.insn i 0x0b, 0x0, s5, a2, 1
.insn i 0x0b, 0x0, s8, a3, 1
mul s11,s3,a1
 mul t5,s4,t4
 add s11,s11,t5
mul t5,s2,t3
 add s11,s11,t5
mul t5,s6,t1
 add s11,s11,t5
 mul t5,s7,a7
 add s11,s11,t5
mul t5,s5,a6
 add s11,s11,t5
mul t5,s9,a0
 add s11,s11,t5
 mul t5,s10,s1
 add s11,s11,t5
mul t5,s8,t0
 add s11,s11,t5
srai s11,s11,7
.insn r 0x2b, 0x3, 0x38, s11, s11, x8
.insn s 0x2b, 0x0, s11, 1(a5)
.insn i 0x0b, 0x0, s3, a4, 1
.insn i 0x0b, 0x0, s6, a2, 1
.insn i 0x0b, 0x0, s9, a3, 1
mul s11,s4,a1
 mul t5,s2,t4
 add s11,s11,t5
mul t5,s3,t3
 add s11,s11,t5
mul t5,s7,t1
 add s11,s11,t5
 mul t5,s5,a7
 add s11,s11,t5
mul t5,s6,a6
 add s11,s11,t5
mul t5,s10,a0
 add s11,s11,t5
 mul t5,s8,s1
 add s11,s11,t5
mul t5,s9,t0
 add s11,s11,t5
srai s11,s11,7
.option norvc
.insn r 0x2b, 0x3, 0x38, s11, s11, x8
.insn s 0x2b, 0x0, s11, 1(a5)
.option pop

# 0 "" 2
 #NO_APP
	lw	a4,0(sp)
	bne	a4,t6,.L9
	lw	a2,8(sp)
	lw	s11,0(sp)
	lw	t2,4(sp)
	lw	a5,12(sp)
	addi	a2,a2,9
	addi	t2,t2,36
	addi	s11,s11,64
	bne	a5,a2,.L10
	li	a5,268435456
	li	a4,1
	sw	a4,8(a5)
	lw	a5,12(sp)
	li	a6,0
	li	a0,0
	addi	a1,a5,36
	li	a2,6
	li	a7,1152
.L11:
	addi	a3,a1,-36
.L15:
	li	a5,0
.L12:
	add	a4,a3,a5
	lb	a4,0(a4)
	addi	a5,a5,1
	add	a0,a0,a4
	bne	a5,a2,.L12
	addi	a3,a3,6
	bne	a3,a1,.L15
	addi	a6,a6,36
	addi	a1,a3,36
	bne	a6,a7,.L11
	lw	s0,60(sp)
	slli	a0,a0,16
	lw	s1,56(sp)
	lw	s2,52(sp)
	lw	s3,48(sp)
	lw	s4,44(sp)
	lw	s5,40(sp)
	lw	s6,36(sp)
	lw	s7,32(sp)
	lw	s8,28(sp)
	lw	s9,24(sp)
	lw	s10,20(sp)
	lw	s11,16(sp)
	srli	a0,a0,16
	addi	sp,sp,64
	jr	ra
	.size	main, .-main
	.bss
	.align	2
	.set	.LANCHOR0,. + 0
	.type	weight, @object
	.size	weight, 288
weight:
	.zero	288
	.type	output, @object
	.size	output, 1152
output:
	.zero	1152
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
