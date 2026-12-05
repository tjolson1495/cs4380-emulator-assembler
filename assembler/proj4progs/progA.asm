START   .STR "Please enter the Fibonacci term you would like computed: "
TERM    .STR "Term "
OUTPUT  .STR " in the Fibonacci sequence is: "

        LDA R3, START   
        TRP #5           
        TRP #2          ; Get n
        MOVI R1, #2     ; Initilize a
        MOVI R2, #-1    ; Initilize b
        MOVI R5, #0     ; Initialize k

LOOP    ADD R4, R2, R1  ; c = a + b
        CMP R6, R5, R3  ; while k < n
        BLT R6, RESET
        BRZ R6, FINISH
        BGT R6, FINISH

RESET   MOV R1, R2      ; a = b
        MOV R2, R4      ; b = c
        ADDI R5, R5, #1 ; k++
        JMP LOOP

FINISH  MOV R7, R3
        LDA R3, TERM
        TRP #5
        MOV R3, R7
        TRP #1
        LDA R3, OUTPUT
        TRP #5
        MOV R3, R4
        TRP #1
        MOVI R3, '\n'
        TRP #3
        TRP #0