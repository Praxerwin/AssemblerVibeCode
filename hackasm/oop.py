"""Ассемблер, который хранит состояние двух проходов в объекте."""

from .common import (
    FIRST_VARIABLE, PREDEFINED, ROM_SIZE, SCREEN, AssemblyError,
    address_literal, commands, encode_c, label_name, run_cli,
)


class Assembler:
    def __init__(self):
        self._symbols = PREDEFINED.copy()
        self._next_variable = FIRST_VARIABLE

    @classmethod
    def assemble(cls, source: str) -> list[str]:
        assembler = cls()
        instructions = assembler._collect_labels(source)
        return [assembler._encode(line, command) for line, command in instructions]

    def _collect_labels(self, source: str) -> list[tuple[int, str]]:
        instructions = []
        for line, command in commands(source):
            if len(instructions) == ROM_SIZE:
                raise AssemblyError(line, "превышен размер ПЗУ Hack")
            if command.startswith("("):
                name = label_name(command, line)
                if name in self._symbols:
                    raise AssemblyError(line, f"повторное определение {name!r}")
                self._symbols[name] = len(instructions)
            else:
                instructions.append((line, command))
        return instructions

    def _encode(self, line: int, command: str) -> str:
        if not command.startswith("@"):
            return encode_c(command, line)

        operand = command[1:]
        address = address_literal(operand, line)
        if address is None:
            address = self._resolve_symbol(operand, line)
        return f"{address:016b}"

    def _resolve_symbol(self, name: str, line: int) -> int:
        if name not in self._symbols:
            if self._next_variable == SCREEN:
                raise AssemblyError(line, "закончились адреса для переменных")
            self._symbols[name] = self._next_variable
            self._next_variable += 1
        return self._symbols[name]


def main() -> int:
    return run_cli(Assembler.assemble, "Объектно-ориентированный ассемблер Hack")


if __name__ == "__main__":
    raise SystemExit(main())
