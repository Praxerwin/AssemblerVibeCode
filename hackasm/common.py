"""Формат команд Hack и общий интерфейс командной строки."""

import argparse
import re
from collections.abc import Callable, Iterator
from pathlib import Path

ROM_SIZE = 32768
FIRST_VARIABLE = 16
SCREEN = 16384

PREDEFINED = {
    **{f"R{i}": i for i in range(16)},
    "SP": 0, "LCL": 1, "ARG": 2, "THIS": 3, "THAT": 4,
    "SCREEN": SCREEN, "KBD": 24576,
}
SYMBOL = re.compile(r"[A-Za-z_.$:][A-Za-z0-9_.$:]*")
NUMBER = re.compile(r"[0-9]+")

COMP = {
    "0": "0101010", "1": "0111111", "-1": "0111010",
    "D": "0001100", "A": "0110000", "M": "1110000",
    "!D": "0001101", "!A": "0110001", "!M": "1110001",
    "-D": "0001111", "-A": "0110011", "-M": "1110011",
    "D+1": "0011111", "A+1": "0110111", "M+1": "1110111",
    "D-1": "0001110", "A-1": "0110010", "M-1": "1110010",
    "D+A": "0000010", "D+M": "1000010",
    "D-A": "0010011", "D-M": "1010011",
    "A-D": "0000111", "M-D": "1000111",
    "D&A": "0000000", "D&M": "1000000",
    "D|A": "0010101", "D|M": "1010101",
}
DEST = {
    "": "000", "M": "001", "D": "010", "DM": "011",
    "A": "100", "AM": "101", "AD": "110", "ADM": "111",
}
JUMP = {
    "": "000", "JGT": "001", "JEQ": "010", "JGE": "011",
    "JLT": "100", "JNE": "101", "JLE": "110", "JMP": "111",
}


class AssemblyError(ValueError):
    def __init__(self, line: int, message: str):
        super().__init__(f"{line}: {message}")


def commands(source: str) -> Iterator[tuple[int, str]]:
    for line, text in enumerate(source.splitlines(), start=1):
        command = "".join(text.partition("//")[0].split())
        if command:
            yield line, command


def check_symbol(name: str, line: int) -> None:
    if not SYMBOL.fullmatch(name):
        raise AssemblyError(line, f"недопустимый символ {name!r}")


def label_name(command: str, line: int) -> str:
    if not command.endswith(")"):
        raise AssemblyError(line, "ожидалась метка вида (NAME)")
    name = command[1:-1]
    check_symbol(name, line)
    return name


def address_literal(operand: str, line: int) -> int | None:
    if not NUMBER.fullmatch(operand):
        check_symbol(operand, line)
        return None

    digits = operand.lstrip("0") or "0"
    if len(digits) > 5 or int(digits) >= ROM_SIZE:
        raise AssemblyError(line, "адрес должен быть в диапазоне 0–32767")
    return int(digits)


def encode_c(command: str, line: int) -> str:
    body, semicolon, jump = command.partition(";")
    dest, equals, comp = body.partition("=")
    if not equals:
        dest, comp = "", dest

    dest_bits = DEST.get("".join(sorted(dest)))
    if dest_bits is None or (equals and not dest):
        raise AssemblyError(line, f"недопустимое поле dest {dest!r}")
    if comp not in COMP:
        raise AssemblyError(line, f"недопустимое поле comp {comp!r}")
    if jump not in JUMP or (semicolon and not jump):
        raise AssemblyError(line, f"недопустимое поле jump {jump!r}")
    return "111" + COMP[comp] + dest_bits + JUMP[jump]


def run_cli(assemble: Callable[[str], list[str]], description: str) -> int:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("source", type=Path, help="входной файл .asm")
    parser.add_argument("-o", "--output", type=Path, help="выходной файл .hack")
    args = parser.parse_args()
    output = args.output or args.source.with_suffix(".hack")

    try:
        if output.resolve() == args.source.resolve() or (
            output.exists() and args.source.exists() and output.samefile(args.source)
        ):
            parser.exit(1, "Ошибка: входной и выходной файлы совпадают.\n")
        words = assemble(args.source.read_text(encoding="utf-8-sig"))
        output.write_text("".join(f"{word}\n" for word in words),
                          encoding="ascii", newline="\n")
    except (AssemblyError, OSError, UnicodeError) as error:
        parser.exit(1, f"Ошибка: {args.source}: {error}\n")
    return 0
