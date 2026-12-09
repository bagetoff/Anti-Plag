import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def find_gpp() -> str | None:
    base_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
    local_gpp = base_dir / "mingw64" / "bin" / "g++.exe"

    if local_gpp.exists():
        return str(local_gpp)

    return shutil.which("g++")


def compile_to_asm(code: str, gpp_path: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = Path(tmpdir) / "source.cpp"
        asm_path = Path(tmpdir) / "source.s"
        src_path.write_text(code, encoding="utf-8")

        env = os.environ.copy()
        gpp_bin_dir = str(Path(gpp_path).parent)
        env["PATH"] = gpp_bin_dir + os.pathsep + env.get("PATH", "")

        cmd = [
            gpp_path,
            "-S",
            "-O2",
            "-fno-asynchronous-unwind-tables",
            "-fno-ident",
            str(src_path),
            "-o",
            str(asm_path),
        ]

        creation_flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10,
                env=env,
                creationflags=creation_flags,
            )
        except subprocess.TimeoutExpired:
            return False, "Превышено время компиляции"
        except Exception as e:
            return False, f"Ошибка запуска GCC: {e}"

        if proc.returncode != 0:
            err_line = (proc.stderr.strip().splitlines() or ["Ошибка компиляции"])[0]
            return False, err_line

        return True, asm_path.read_text(encoding="utf-8", errors="replace")


def normalize_asm(asm_text: str) -> list[str]:
    instructions = []
    for raw_line in asm_text.splitlines():
        line = raw_line.split("#", 1)[0].strip()

        if not line:
            continue

        if line.startswith(".") or line.endswith(":"):
            continue

        parts = line.split(None, 1)
        opcode = parts[0]
        operands = parts[1] if len(parts) > 1 else ""

        operands = re.sub(r"\.L\w+", "LBL", operands)
        operands = re.sub(r"-?\d+\(%rsp\)", "STK", operands)
        operands = re.sub(r"\$-?\d+", "IMM", operands)

        instructions.append(f"{opcode} {operands}".strip())

    return instructions


def compare_asm(text_a: str, text_b: str, lev_sim_func, kgram_sim_func, k: int = 3) -> dict:
    gpp = find_gpp()
    if not gpp:
        msg = "Компилятор g++ не найден (положите mingw64 рядом с программой)"
        return {
            "ok": False,
            "value": None,
            "note": msg,
            "asm_a": msg,
            "asm_b": msg,
        }

    ok_a, res_a = compile_to_asm(text_a, gpp)
    ok_b, res_b = compile_to_asm(text_b, gpp)

    asm_a_text = res_a if ok_a else f"Ошибка компиляции 1-го файла:\n{res_a}"
    asm_b_text = res_b if ok_b else f"Ошибка компиляции 2-го файла:\n{res_b}"

    if not ok_a:
        return {
            "ok": False,
            "value": None,
            "note": f"1-й файл не скомпилировался: {res_a}",
            "asm_a": asm_a_text,
            "asm_b": asm_b_text,
        }

    if not ok_b:
        return {
            "ok": False,
            "value": None,
            "note": f"2-й файл не скомпилировался: {res_b}",
            "asm_a": asm_a_text,
            "asm_b": asm_b_text,
        }

    ins_a = normalize_asm(res_a)
    ins_b = normalize_asm(res_b)

    if not ins_a or not ins_b:
        return {
            "ok": False,
            "value": None,
            "note": "После оптимизации -O2 не осталось инструкций",
            "asm_a": asm_a_text,
            "asm_b": asm_b_text,
        }

    lev = lev_sim_func(ins_a, ins_b)
    kgr = kgram_sim_func(ins_a, ins_b, k)
    score = round((lev * 0.5 + kgr * 0.5) * 100)

    return {
        "ok": True,
        "value": score,
        "note": f"Компиляция файлов (GCC v16.2.0 -O2)\n{len(ins_a)} инструкций в 1-ом файле, {len(ins_b)} - во 2-ом",
        "asm_a": asm_a_text,
        "asm_b": asm_b_text,
    }
