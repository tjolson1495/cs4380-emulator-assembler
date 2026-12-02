#include "emu4380.h"
#include "gtest/gtest.h"
#include <algorithm>
#include <iostream>
#include <iterator>
#include <sstream>

namespace {

enum { AND_ = 27, OR_ = 28, TRP_ = 31, ALCI_ = 32, ALLC_ = 33, IALLC_ = 34,
       PSHR_ = 35, PSHB_ = 36, POPR_ = 37, POPB_ = 38, CALL_ = 39, RET_ = 40 };

// Write one 8-byte instruction at addr
void put(unsigned int addr, unsigned char op, unsigned char a = 0,
         unsigned char b = 0, unsigned char c = 0, unsigned int imm = 0) {
    prog_mem[addr] = op;
    prog_mem[addr + 1] = a;
    prog_mem[addr + 2] = b;
    prog_mem[addr + 3] = c;
    for (int i = 0; i < 4; ++i)
        prog_mem[addr + 4 + i] = (imm >> (8 * i)) & 0xFF;
}

// Run the instruction at PC
void step() {
    ASSERT_TRUE(fetch());
    ASSERT_TRUE(decode());
    ASSERT_TRUE(execute());
}

}  // namespace

class P4 : public ::testing::Test {
protected:
    void SetUp() override {
        init_mem(512);
        std::fill(std::begin(reg_file), std::end(reg_file), 0u);
        std::fill(std::begin(cntrl_regs), std::end(cntrl_regs), 0u);
        reg_file[SL] = 256;     // empty stack: SP == SB == 512
        reg_file[SB] = 512;
        reg_file[SP] = 512;
    }
};

// Logical, not bitwise: 4 and 2 are both "true", but 4 & 2 == 0
TEST_F(P4, AndOr) {
    reg_file[R1] = 4;
    reg_file[R2] = 2;
    reg_file[R3] = 0;
    put(0,  AND_, R4, R1, R2);   // 1
    put(8,  AND_, R5, R1, R3);   // 0
    put(16, OR_,  R6, R3, R2);   // 1
    put(24, OR_,  R7, R3, R3);   // 0
    for (int i = 0; i < 4; ++i) step();
    EXPECT_EQ(reg_file[R4], 1u);
    EXPECT_EQ(reg_file[R5], 0u);
    EXPECT_EQ(reg_file[R6], 1u);
    EXPECT_EQ(reg_file[R7], 0u);
}

// PSHR moves SP down 4 and stores the word; POPR undoes it
TEST_F(P4, PshrPopr) {
    reg_file[R1] = 0xDEADBEEF;
    put(0, PSHR_, R1);
    put(8, POPR_, R2);
    step();
    EXPECT_EQ(reg_file[SP], 508u);
    EXPECT_EQ(readWord(508), 0xDEADBEEFu);
    step();
    EXPECT_EQ(reg_file[R2], 0xDEADBEEFu);
    EXPECT_EQ(reg_file[SP], 512u);
}

// PSHB keeps only the least significant byte; POPB brings one byte back
TEST_F(P4, PshbPopb) {
    reg_file[R1] = 0x1234ABCD;
    put(0, PSHB_, R1);
    put(8, POPB_, R2);
    step();
    EXPECT_EQ(reg_file[SP], 511u);
    EXPECT_EQ(prog_mem[511], 0xCD);
    step();
    EXPECT_EQ(reg_file[R2], 0xCDu);
    EXPECT_EQ(reg_file[SP], 512u);
}

// CALL pushes the return address (next instruction) and jumps; RET returns
TEST_F(P4, CallRet) {
    put(0, CALL_, 0, 0, 0, 40);
    put(40, RET_);
    step();
    EXPECT_EQ(reg_file[PC], 40u);
    EXPECT_EQ(reg_file[SP], 508u);
    EXPECT_EQ(readWord(508), 8u);
    step();
    EXPECT_EQ(reg_file[PC], 8u);
    EXPECT_EQ(reg_file[SP], 512u);
}

// ALCI, ALLC and IALLC each return the old HP and move HP up
TEST_F(P4, Heap) {
    reg_file[HP] = 100;
    prog_mem[300] = 24;          // the 4-byte size stored at address 300
    reg_file[R4] = 300;
    put(0,  ALCI_,  R1, 0, 0, 16);
    put(8,  ALLC_,  R2, 0, 0, 300);
    put(16, IALLC_, R3, R4);
    step();
    EXPECT_EQ(reg_file[R1], 100u);
    EXPECT_EQ(reg_file[HP], 116u);
    step();
    EXPECT_EQ(reg_file[R2], 116u);
    EXPECT_EQ(reg_file[HP], 140u);
    step();
    EXPECT_EQ(reg_file[R3], 140u);
    EXPECT_EQ(reg_file[HP], 164u);
}

// SP may not go below SL: pushing on a full stack exits with code 1
TEST_F(P4, PushBelowSL) {
    reg_file[SL] = reg_file[SP] = reg_file[SB] = 200;
    put(0, PSHR_, R1);
    EXPECT_EXIT(step(), ::testing::ExitedWithCode(1), "");
}

// SP may not go above SB: popping an empty stack exits with code 1
TEST_F(P4, PopAboveSB) {
    reg_file[SL] = reg_file[SP] = reg_file[SB] = 200;
    put(0, POPR_, R1);
    EXPECT_EXIT(step(), ::testing::ExitedWithCode(1), "");
}

// SP exactly at SL is legal (the range is inclusive)
TEST_F(P4, SpAtSL) {
    reg_file[SL] = 200;
    reg_file[SP] = reg_file[SB] = 204;
    put(0, PSHR_, R1);
    step();
    EXPECT_EQ(reg_file[SP], 200u);
}

// TRP #5 prints a Pascal-style string: length byte, characters, 0
TEST_F(P4, Trp5) {
    unsigned char s[] = {3, 'a', 'b', 'c', 0};
    std::copy(std::begin(s), std::end(s), prog_mem + 100);
    reg_file[R3] = 100;
    put(0, TRP_, 0, 0, 0, 5);
    testing::internal::CaptureStdout();
    step();
    EXPECT_EQ(testing::internal::GetCapturedStdout(), "abc");
}

// TRP #6 reads a line and stores it Pascal-style, without the newline
TEST_F(P4, Trp6) {
    std::istringstream in("hello\nrest\n");
    std::streambuf* old = std::cin.rdbuf(in.rdbuf());
    reg_file[R3] = 100;
    put(0, TRP_, 0, 0, 0, 6);
    step();
    std::cin.rdbuf(old);
    const unsigned char want[] = {5, 'h', 'e', 'l', 'l', 'o', 0};
    for (int i = 0; i < 7; ++i) EXPECT_EQ(prog_mem[100 + i], want[i]) << i;
}
