	.file	"dwconv_simd_al_asm.c"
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
	addi	sp,sp,-48
	addi	t2,t2,%lo(.LANCHOR0)
	lui	a6,%hi(input+272)
	li	a0,1103515648
	li	a1,12288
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
	mv	a7,t2
	mv	t6,t2
	addi	a6,a6,%lo(input+272)
	addi	a0,a0,-403
	addi	a1,a1,57
	li	t5,0
	li	a4,1
	li	t4,3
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
	bne	a6,a2,.L8
	mv	t1,t6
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
	addi	t5,t5,16
	addi	t6,t6,9
	addi	a6,a6,256
	bne	t5,t0,.L2
	lui	a5,%hi(rng_state)
	sw	a4,%lo(rng_state)(a5)
	lui	s2,%hi(input-224)
	li	a5,268435456
	li	a4,1
	li	s1,4096
	sw	a4,4(a5)
	addi	t2,t2,72
	addi	s2,s2,%lo(input-224)
	addi	s1,s1,-1824
	li	t0,224
	li	s0,16711680
	li	a0,3
	li	t6,13
.L11:
	lb	a5,1(a7)
	lb	a3,2(a7)
	lb	a1,5(a7)
	lbu	a6,4(a7)
	lb	a2,8(a7)
	lbu	a4,7(a7)
	lbu	t4,0(a7)
	lbu	t3,3(a7)
	lbu	t1,6(a7)
	andi	a5,a5,255
	slli	a5,a5,8
	slli	a3,a3,16
	slli	a1,a1,16
	slli	a6,a6,8
	slli	a2,a2,16
	slli	a4,a4,8
	or	a5,a5,t4
	or	a4,a4,t1
	and	a3,a3,s0
	and	a1,a1,s0
	or	a6,a6,t3
	and	a2,a2,s0
	or	a2,a2,a4
	or	a3,a5,a3
	or	a1,a1,a6
	mv	a4,t2
	add	t4,s2,t0
	addi	t5,t0,-224
	j	.L10
.L27:
	addi	t5,t5,16
	addi	a4,a4,2
	addi	t4,t4,16
	beq	t0,t5,.L26
.L10:
	mv	a5,t4
 #APP
# 135 "sw/dwconv_simd_al_asm.c" 1
	.option push
.balign 4
.option norvc
.insn i 0x2b, 0x4, x14, a0, 58
.option rvc
.insn i 0x0b, 0x2, a6, a5, 4
lw t1,0(a5)
 lw t3,16-4(a5)
 lw s3,16(a5)
lw s4,2*16-4(a5)
 lw s5,2*16(a5)
mv s6,a6
 mv s7,t3
 mv s8,s4
.insn r 0x7b, 0x1, 0x48, s6, s6, a3
.insn r 0x7b, 0x1, 0x48, s7, s7, a1
.insn r 0x7b, 0x1, 0x48, s8, s8, a2
add s6,s6,s7
 add s6,s6,s8
srai s6,s6,7
.insn r 0x2b, 0x3, 0x38, s6, s6, x8
.insn s 0x2b, 0x0, s6, 1(a4)
srli s6,a6,8
 srli s7,t3,8
 srli s8,s4,8
.insn r 0x7b, 0x1, 0x48, s6, s6, a3
.insn r 0x7b, 0x1, 0x48, s7, s7, a1
.insn r 0x7b, 0x1, 0x48, s8, s8, a2
add s6,s6,s7
 add s6,s6,s8
srai s6,s6,7
.insn r 0x2b, 0x3, 0x38, s6, s6, x8
.insn s 0x2b, 0x0, s6, 1(a4)
srli s6,a6,16
 slli s9,t1,16
 or s6,s6,s9
srli s7,t3,16
 slli s9,s3,16
 or s7,s7,s9
srli s8,s4,16
 slli s9,s5,16
 or s8,s8,s9
.insn r 0x7b, 0x1, 0x48, s6, s6, a3
.insn r 0x7b, 0x1, 0x48, s7, s7, a1
.insn r 0x7b, 0x1, 0x48, s8, s8, a2
add s6,s6,s7
 add s6,s6,s8
srai s6,s6,7
.insn r 0x2b, 0x3, 0x38, s6, s6, x8
.insn s 0x2b, 0x0, s6, 1(a4)
srli s6,a6,24
 slli s9,t1,8
 or s6,s6,s9
srli s7,t3,24
 slli s9,s3,8
 or s7,s7,s9
srli s8,s4,24
 slli s9,s5,8
 or s8,s8,s9
.insn r 0x7b, 0x1, 0x48, s6, s6, a3
.insn r 0x7b, 0x1, 0x48, s7, s7, a1
.insn r 0x7b, 0x1, 0x48, s8, s8, a2
add s6,s6,s7
.option norvc
 add s6,s6,s8
.option rvc
srai s6,s6,7
.option norvc
.insn r 0x2b, 0x3, 0x38, s6, s6, x8
.insn s 0x2b, 0x0, s6, 1(a4)
.option pop

# 0 "" 2
 #NO_APP
	li	a6,12
.L9:
	add	t1,t4,a6
	lw	a5,0(t1)
 #APP
# 57 "sw/dwconv_simd_al_asm.c" 1
	.insn r 0x7b, 0x1, 0x48, a5, a5, a3
# 0 "" 2
 #NO_APP
	lw	t3,16(t1)
 #APP
# 57 "sw/dwconv_simd_al_asm.c" 1
	.insn r 0x7b, 0x1, 0x48, t3, t3, a1
# 0 "" 2
 #NO_APP
	lw	t1,32(t1)
 #APP
# 57 "sw/dwconv_simd_al_asm.c" 1
	.insn r 0x7b, 0x1, 0x48, t1, t1, a2
# 0 "" 2
 #NO_APP
	add	a5,a5,t3
	add	a5,a5,t1
	add	t1,a4,a6
 #APP
# 277 "sw/requant.h" 1
	srai a5,a5,7
.insn r 0x2b, 0x3, 0x38, a5, a5, x8

# 0 "" 2
 #NO_APP
	sb	a5,-12(t1)
	beq	a6,t6,.L27
	li	a6,13
	j	.L9
.L26:
	addi	t0,t0,256
	addi	a7,a7,9
	addi	t2,t2,196
	bne	t0,s1,.L11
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
	bne	a3,a2,.L16
	addi	a1,a1,196
	bne	a1,t1,.L12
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
	srli	a0,a0,16
	addi	sp,sp,48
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
