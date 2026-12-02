"""Ассемблер без классов: данные передаются между функциями явно."""

from .common import (
    FIRST_VARIABLE, PREDEFINED, ROM_SIZE, SCREEN, AssemblyError,
    address_literal, commands, encode_c, label_name, run_cli,
)


def first_pass(source: str) -> tuple[list[tuple[int, str]], dict[str, int]]:
    """Собрать метки и оставить только машинные инструкции."""
    instructions = []
    symbols = PREDEFINED.copy()
    for line, command in commands(source):
        if len(instructions) == ROM_SIZE:
            raise AssemblyError(line, "превышен размер ПЗУ Hack")
        if command.startswith("("):
            name = label_name(command, line)
            if name in symbols:
                raise AssemblyError(line, f"повторное определение {name!r}")
            symbols[name] = len(instructions)
        else:
            instructions.append((line, command))
    return instructions, symbols


def second_pass(instructions: list[tuple[int, str]], labels: dict[str, int]) -> list[str]:
    """Выделить адреса переменных и закодировать инструкции."""
    symbols = labels.copy()
    next_variable = FIRST_VARIABLE
    words = []
    for line, command in instructions:
        if not command.startswith("@"):
            words.append(encode_c(command, line))
            continue

        operand = command[1:]
        address = address_literal(operand, line)
        if address is None:
            if operand not in symbols:
                if next_variable == SCREEN:
                    raise AssemblyError(line, "закончились адреса для переменных")
                symbols[operand] = next_variable
                next_variable += 1
            address = symbols[operand]
        words.append(f"{address:016b}")
    return words


def assemble(source: str) -> list[str]:
    return second_pass(*first_pass(source))


def main() -> int:
    return run_cli(assemble, "Функциональный ассемблер Hack")


if __name__ == "__main__":
    raise SystemExit(main())
