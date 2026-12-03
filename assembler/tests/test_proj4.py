import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ASM = HERE.parent / "asm4380.py"
EMU = HERE.parent.parent / "emulator" / "emu4380"


def run(tmp, src):
    """Assemble src with the CLI. Returns (CompletedProcess, bin bytes or None)."""
    (tmp / "prog.asm").write_text(src)
    r = subprocess.run([sys.executable, str(ASM), "prog.asm"],
                       capture_output=True, text=True, cwd=tmp)
    out = tmp / "prog.bin"
    return r, (out.read_bytes() if r.returncode == 0 else None)


def ok(tmp, src):
    r, b = run(tmp, src)
    assert r.returncode == 0, r.stdout + r.stderr
    return b


def ins(op, a=0, b=0, c=0, imm=0):
    return bytes([op, a, b, c]) + imm.to_bytes(4, "little")


# 1. AND / OR 
def test_and_or(tmp_path):
    b = ok(tmp_path, "    AND R1, R2, R3\n    OR R4, R5, R6\n")
    assert b[:4] == (4).to_bytes(4, "little")
    assert b[4:] == ins(27, 1, 2, 3) + ins(28, 4, 5, 6)


# 2. Stack instructions and RET 
def test_stack(tmp_path):
    src = ("    PSHR R1\n    PSHB R2\n    POPR R3\n"
           "    POPB R4\n    RET\n")
    b = ok(tmp_path, src)
    assert b[4:] == (ins(35, 1) + ins(36, 2) + ins(37, 3)
                     + ins(38, 4) + ins(40))


# 3. CALL takes a label; forward and backward references 
def test_call_label(tmp_path):
    src = ("top    CALL fn\n"
           "       CALL top\n"
           "       TRP #0\n"
           "fn     RET\n")
    b = ok(tmp_path, src)
    # instructions at 4, 12, 20, 28 > top = 4, fn = 28
    assert b[4:12] == ins(39, imm=28)
    assert b[12:20] == ins(39, imm=4)
    assert b[28:36] == ins(40)


# 4. Heap instructions: ALCI, ALLC (label in data), IALLC 
def test_heap(tmp_path):
    src = ("sz  .INT #16\n"
           "    ALCI R1, #32\n"
           "    ALLC R2, sz\n"
           "    IALLC R3, R4\n")
    b = ok(tmp_path, src)
    assert b[:4] == (8).to_bytes(4, "little")          # code starts after .INT
    assert b[4:8] == (16).to_bytes(4, "little")
    assert b[8:] == ins(32, 1, imm=32) + ins(33, 2, imm=4) + ins(34, 3, 4)


# 5. .BTS reserves zeroed bytes and its label points at the first one 
def test_bts(tmp_path):
    src = ("buf .BTS #5\n"
           "    .BYT #7\n"
           "    LDA R1, buf\n")
    b = ok(tmp_path, src)
    assert b[:4] == (10).to_bytes(4, "little")         # 4 + 5 + 1
    assert b[4:9] == bytes(5)
    assert b[9] == 7
    assert b[10:] == ins(9, 1, imm=4)


# 6. .STR as text, as a number, with an escape 
def test_str(tmp_path):
    src = ('s1  .STR "Hi"\n'
           "s2  .STR #3\n"
           's3  .STR "a\\nb"\n'
           "    LDA R3, s2\n")
    b = ok(tmp_path, src)
    body = bytes([2, 72, 105, 0]) + bytes([3, 0, 0, 0, 0]) + bytes([3, 97, 10, 98, 0])
    assert b[4:4 + len(body)] == body
    assert b[:4] == (4 + len(body)).to_bytes(4, "little")
    assert b[4 + len(body):] == ins(9, 3, imm=8)       # s2 is at address 8


# 7. .STR text containing a comma, a semicolon and spaces 
def test_str_punct(tmp_path):
    b = ok(tmp_path, 's  .STR "a, b; c"\n    TRP #0\n')
    assert b[4:13] == bytes([7]) + b"a, b; c" + bytes([0])
    assert b[13:] == ins(31)


# 8. String traps 
def test_trp56(tmp_path):
    b = ok(tmp_path, "    TRP #5\n    TRP #6\n")
    assert b[4:] == ins(31, imm=5) + ins(31, imm=6)


# 9. .STR length limits: 255 is fine, 256 is rejected 
def test_str_limit(tmp_path):
    b = ok(tmp_path, 's  .STR "%s"\n' % ("x" * 255))
    assert b[4] == 255 and len(b) == 4 + 257
    for bad in ('s  .STR "%s"\n' % ("x" * 256), "s  .STR #256\n"):
        r, _ = run(tmp_path, bad)
        assert r.returncode == 2


# 10. Bad Mark 4 source is rejected: exit 2, message names the line 
@pytest.mark.parametrize("line", [
    "    ALCI R1\n",              # missing immediate
    "    ALCI R1, 32\n",          # immediate needs '#'
    "    CALL\n",                 # missing label
    "    CALL nowhere\n",         # undefined label
    "    RET R1\n",               # RET takes no operands
    "    PSHR\n",                 # missing register
    "    AND R1, R2\n",           # missing third register
    "    POPB #3\n",              # number where a register belongs
    "    .BTS\n",                 # missing size
    "    .BTS #-4\n",             # size must be unsigned
    '    .STR "abc\n',            # unterminated string
])
def test_bad(tmp_path, line):
    r, _ = run(tmp_path, line + "    TRP #0\n")
    assert r.returncode == 2
    assert "line" in r.stdout.lower() + r.stderr.lower()


# 11. Directives must come before the first instruction 
def test_data_after_code(tmp_path):
    r, _ = run(tmp_path, '    TRP #0\ns  .STR "x"\n')
    assert r.returncode == 2


#  end to end: assemble, then run on the emulator 
def emu(tmp, src):
    ok(tmp, src)
    r = subprocess.run([str(EMU), "prog.bin"], capture_output=True, text=True,
                       cwd=tmp, stdin=subprocess.DEVNULL, timeout=20)
    return r.stdout


@pytest.mark.skipif(not EMU.is_file(), reason="emulator not built")
def test_run_push_pop(tmp_path):
    src = ("    MOVI R3, #42\n    PSHR R3\n    MOVI R3, #0\n"
           "    POPR R3\n    TRP #1\n    TRP #0\n")
    assert emu(tmp_path, src).startswith("42")


@pytest.mark.skipif(not EMU.is_file(), reason="emulator not built")
def test_run_call_str(tmp_path):
    src = ('msg .STR "Hi!\\n"\n'
           "    CALL say\n"
           "    TRP #0\n"
           "say LDA R3, msg\n"
           "    TRP #5\n"
           "    RET\n")
    assert emu(tmp_path, src).startswith("Hi!\n")
