PROMPT1  .STR "Welcome to the Prime Number Generator\n\n"
PROMPT2  .STR "This program searches for and displays the first 20 prime numbers greater than or equal to a user provided bound.\n\n"
PROMPT3  .STR "Please enter a lower bound: "
PROMPT4  .STR "The first 20 prime numbers greater than or equal to "
PROMPT5  .STR " are: \n"
LIMIT    .INT #20
PRIMES   .INT #0
VALUE    .INT #0

START    LDA R3, PROMPT1
         TRP #5
         LDA R3, PROMPT2
         TRP #5
         LDA R3, PROMPT3
         TRP #5
         TRP #2              ; cin >> startValue;
         STR R3, VALUE
         MOV R1, R3          ; n = startValue
         ALCI R7, #80        ; 80 = 20 words * 4 bytes
         STR R7, PRIMES      ; primes[limit]
         MOVI R6, #0         ; ip = 0
LOOP     CALL IS_PRIME       ; while
         BNZ R4, STORE
         BRZ R4, NEXT

STORE    ISTR R1, R7        
         ADDI R7, R7, #4 
         ADDI R6, R6, #1    ; ip = ip + 1
         CMPI R5, R6, #20   ; while (ip < limit)
         BLT  R5, NEXT
         JMP PRINT

NEXT     ADDI R1, R1, #1    ; n = n + 1
         JMP LOOP

IS_PRIME CMPI R2, R1, #2    ; Does n = 2 ?
         BLT R2, FALSE      ; n < 2
         BRZ R2, TRUE       ; n = 2
         MOVI R8, #2        ; i = 2
FOR      CALL MOD
         BRZ R11, FALSE
         DIV R9, R1, R8     ; n/i
         CMP R10, R8, R9    ; i < n/i
         ADDI R8, R8, #1    ; i = i + 1
         BLT R10, FOR
         JMP TRUE

FALSE    MOVI R4, #0
         RET

TRUE     MOVI R4, #1
         RET

MOD      SDIV R9, R1, R8    ; n mod i
         MUL R10, R9, R8      
         SUB R11, R1, R10
         RET                ; RET in R11

PRINT    LDA R3, PROMPT4
         TRP #5
         LDR R3, VALUE
         TRP #1
         LDA R3, PROMPT5
         TRP #5
         LDR R7, PRIMES
         MOVI R4, #0
PRNT_LP  ILDR R3, R7
         TRP #1
         MOVI R3, #10
         TRP #3
         ADDI R7, R7, #4
         ADDI R4, R4, #1
         CMPI R5, R4, #20
         BLT R5, PRNT_LP
         TRP #0