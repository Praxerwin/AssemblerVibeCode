# AssemblerVibeCode

Две реализации ассемблера для компьютера Hack из курса Nand2Tetris. Обе превращают файл `.asm` в текстовый файл `.hack` с одной 16-битной машинной командой на строку.

Нужен **Python 3.10 или новее**. Достаточно стандартной библиотеки.

## Запуск

Выполните из корня репозитория.

```bash
python -m hackasm.functional examples/sum.asm
python -m hackasm.oop examples/sum.asm -o examples/sum-oop.hack
```

По умолчанию результат записывается рядом с исходником с расширением `.hack`. Параметр `-o` задаёт другой путь. При ошибке в программе ассемблер выводит имя файла и номер строки и завершает работу с кодом 1.

Файл [examples/sum.asm](examples/sum.asm) складывает 2 и 3 и сохраняет результат в `R0`. В нём есть переменная `sum`, метка `END` и переход `0;JMP`. Ожидаемые машинные команды лежат в [tests/sum.expected](tests/sum.expected).

## Две реализации

| Файл | Как устроен |
| --- | --- |
| [hackasm/functional.py](hackasm/functional.py) | Функция `first_pass` возвращает инструкции и таблицу меток. Функция `second_pass` получает эти данные и возвращает машинные слова. |
| [hackasm/oop.py](hackasm/oop.py) | Для каждой сборки создаётся объект `Assembler`. Он хранит таблицу символов и счётчик адресов переменных, а работу делит между методами. |
| [hackasm/common.py](hackasm/common.py) | Обе реализации используют одни таблицы кодов Hack, функции разбора команд и интерфейс командной строки. |

Первый проход считает машинные инструкции и запоминает адреса меток `(NAME)`. Второй кодирует A-команды `@value` и C-команды вида `dest=comp;jump`. Для новой переменной выделяется очередной адрес RAM, начиная с 16. Предопределённые символы, например `R0`, `SCREEN` и `KBD`, известны сразу.

## Тесты и GitHub Actions

```bash
python -m unittest discover -s tests -v
```

Один набор тестов проверяет обе реализации и их CLI. GitHub Actions запускает его на Python 3.10 и 3.14 при pull request, обновлении `main` и отправке тега `v*`. После успешных тестов в `main` или на теге workflow упаковывает оба ассемблера в файлы `.pyz`, проверяет их на примере и сохраняет их вместе с `sum.hack` в артефакте `hack-assemblers`. Тег версии, например `v1.0.0`, дополнительно создаёт GitHub Release с теми же файлами.

Файл `.pyz` запускается напрямую через Python, например `python hackasm-functional.pyz program.asm`.

## Источники

- [Учебный репозиторий nand2tetris_spmi на GitVerse](https://gitverse.ru/oleg.v.kosarev/nand2tetris_spmi)
- [Nand2Tetris, Project 6: The Assembler](https://www.nand2tetris.org/project06)
