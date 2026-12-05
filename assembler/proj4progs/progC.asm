START   .STR "Please enter the Fibonacci term you would like computed: "
TERM    .STR "Term "
OUTPUT  .STR " in the Fibonacci sequence is: "

        ; a -> R1
        ; b -> R2
        ; n -> R3
        ; c -> R4
        ; k -> R5
        ; R6 for compare/branch
        ; R7 for storing n

        LDA R3, START   
        TRP #5           
        TRP #2          ; Get n
        MOV R7, R3
        CALL FIB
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

FIB     CMPI R6, R3, #1     ; Check Base Case: n=1
        BRZ R6, BASE1
        CMPI R6, R3, #2     ; Check Base Case: n=2
        BRZ R6, BASE2
        MOVI R1, #0         ; Initilize a
        MOVI R2, #1         ; Initilize b
        MOVI R5, #2         ; Initialize k    
        CALL FIBR
        RET 

BASE2   MOVI R4, #1
        RET

BASE1   MOVI R4, #0
        RET
        
FIBR    ADD R4, R2, R1      ; c = a + b
        ADDI R5, R5, #1     ; k = k + 1
        CMP R6, R5, R3      ; while k < n
        BRZ R6, DONE
        MOV R1, R2          ; a = b
        MOV R2, R4          ; b = c
        CALL FIBR
DONE    RET