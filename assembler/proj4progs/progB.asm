DIVIDE  .STR "Please enter an integer dividend: "
BY      .STR "Please enter an integer divisor: "
IS      .STR " divided by "
OUTPUT  .STR " results in a remainder of: "

        LDA R3, DIVIDE  ; Get first number
        TRP #5
        TRP #2
        MOV R1, R3

        LDA R3, BY      ; Get second number
        TRP #5
        TRP #2
        MOV R2, R3

        CALL MOD

        MOV R3, R1      ; Print the result
        TRP #1
        LDA R3, IS
        TRP #5
        MOV R3, R2
        TRP #1
        LDA R3, OUTPUT  
        TRP #5
        MOV R3, R6
        TRP #1
        MOVI R3, '\n'
        TRP #3

        TRP #0          ; Close the program

MOD     SDIV R4, R1, R2 ; Compute mod
        MUL R5, R4, R2  
        SUB R6, R1, R5
        RET