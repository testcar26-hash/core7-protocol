.intel_syntax noprefix
.global asm_guard_calc
.global asm_pwm_scale
.text

# Подпрограмма 1: Аппаратная защита датчика (RDI = sensor -> RAX)
asm_guard_calc:
    mov rax, rdi
    cmp rax, 100
    jg .overload
    add rax, 10
    ret
.overload:
    sub rax, 35
    ret

# Подпрограмма 2: Аппаратный расчёт ШИМ-сигнала (RDI = power -> RAX = power * 2 + 5)
asm_pwm_scale:
    mov rax, rdi
    imul rax, 2
    add rax, 5
    ret

.section .note.GNU-stack,"",@progbits
