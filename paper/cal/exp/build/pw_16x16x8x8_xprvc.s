	.file	"pwconv_asm.c"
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
	lui	a0,%hi(.LANCHOR0)
	addi	sp,sp,-48
	addi	a0,a0,%lo(.LANCHOR0)
	li	a7,1103515648
	li	a6,12288
	sw	s0,44(sp)
	sw	s1,40(sp)
	sw	s2,36(sp)
	sw	s3,32(sp)
	sw	s4,28(sp)
	sw	s5,24(sp)
	sw	s6,20(sp)
	sw	s7,16(sp)
	sw	s8,12(sp)
	sw	s9,8(sp)
	sw	s10,4(sp)
	sw	s11,0(sp)
	mv	a5,a0
	addi	a1,a0,16
	addi	t1,a0,1040
	addi	a7,a7,-403
	addi	a6,a6,57
	li	a3,1
.L2:
	addi	a2,a1,-16
.L3:
	mul	a3,a3,a7
	addi	a2,a2,1
	add	a3,a3,a6
	srli	a4,a3,16
	andi	a4,a4,255
	addi	a4,a4,-128
	srai	a4,a4,2
	sb	a4,-1(a2)
	bne	a2,a1,.L3
	addi	a1,a2,16
	bne	a1,t1,.L2
	li	a7,1103515648
	li	a6,12288
	addi	a7,a7,-403
	addi	a6,a6,57
	addi	a1,a0,1040
	addi	t1,a0,1296
.L4:
	addi	a2,a1,-16
.L5:
	mul	a3,a3,a7
	addi	a2,a2,1
	add	a3,a3,a6
	srli	a4,a3,16
	andi	a4,a4,255
	addi	a4,a4,-128
	srai	a4,a4,3
	sb	a4,-1(a2)
	bne	a1,a2,.L5
	addi	a1,a1,16
	bne	a1,t1,.L4
	lui	a4,%hi(rng_state)
	sw	a3,%lo(rng_state)(a4)
	li	a4,268435456
	li	a3,1
	sw	a3,4(a4)
	lui	a4,%hi(.LANCHOR0+1280)
	addi	a0,a0,1024
	addi	a1,a4,%lo(.LANCHOR0+1280)
	li	a2,16
.L7:
	mv	a4,a0
	mv	a3,a1
 #APP
# 108 "sw/pwconv_asm.c" 1
	.option push
.balign 4
.option norvc
lb t5,0(a5)
lb t6,1(a5)
lb t0,2(a5)
lb t2,3(a5)
lb s0,4(a5)
lb s1,5(a5)
lb s2,6(a5)
lb s3,7(a5)
lb s4,8(a5)
lb s5,9(a5)
lb s6,10(a5)
lb s7,11(a5)
lb s8,12(a5)
lb s9,13(a5)
lb s10,14(a5)
lb s11,15(a5)
.insn i 0x2b, 0x4, x14, a2, 44
.option rvc
.insn i 0x0b, 0x0, t3, a4, 1
.insn i 0x0b, 0x0, t4, a4, 1
mul a6,t5,t3
.insn i 0x0b, 0x0, t3, a4, 1
mul a7,t6,t4
 add a6,a6,a7
.insn i 0x0b, 0x0, t4, a4, 1
mul a7,t0,t3
 add a6,a6,a7
.insn i 0x0b, 0x0, t3, a4, 1
mul a7,t2,t4
 add a6,a6,a7
.insn i 0x0b, 0x0, t4, a4, 1
mul a7,s0,t3
 add a6,a6,a7
.insn i 0x0b, 0x0, t3, a4, 1
mul a7,s1,t4
 add a6,a6,a7
.insn i 0x0b, 0x0, t4, a4, 1
mul a7,s2,t3
 add a6,a6,a7
.insn i 0x0b, 0x0, t3, a4, 1
mul a7,s3,t4
 add a6,a6,a7
.insn i 0x0b, 0x0, t4, a4, 1
mul a7,s4,t3
 add a6,a6,a7
.insn i 0x0b, 0x0, t3, a4, 1
mul a7,s5,t4
 add a6,a6,a7
.insn i 0x0b, 0x0, t4, a4, 1
mul a7,s6,t3
 add a6,a6,a7
.insn i 0x0b, 0x0, t3, a4, 1
mul a7,s7,t4
 add a6,a6,a7
.insn i 0x0b, 0x0, t4, a4, 1
mul a7,s8,t3
 add a6,a6,a7
.insn i 0x0b, 0x0, t3, a4, 1
mul a7,s9,t4
 add a6,a6,a7
.insn i 0x0b, 0x0, t4, a4, 1
mul a7,s10,t3
 add a6,a6,a7
mul a7,s11,t4
.option norvc
 add a6,a6,a7
.option rvc
srai a6,a6,7
.option norvc
.insn r 0x2b, 0x3, 0x38, a6, a6, x8
.insn s 0x2b, 0x0, a6, 1(a3)
.option pop

# 0 "" 2
 #NO_APP
	addi	a5,a5,16
	addi	a1,a1,16
	bne	a0,a5,.L7
	li	a5,268435456
	li	a4,1
	sw	a4,8(a5)
	lui	a5,%hi(.LANCHOR0+1280)
	addi	a4,a5,%lo(.LANCHOR0+1280)
	addi	a3,a4,16
	addi	a2,a4,1040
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
	lw	s0,44(sp)
	slli	a0,a0,16
	lw	s1,40(sp)
	lw	s2,36(sp)
	lw	s3,32(sp)
	lw	s4,28(sp)
	lw	s5,24(sp)
	lw	s6,20(sp)
	lw	s7,16(sp)
	lw	s8,12(sp)
	lw	s9,8(sp)
	lw	s10,4(sp)
	lw	s11,0(sp)
	srli	a0,a0,16
	addi	sp,sp,48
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
