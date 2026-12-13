"""Перевод учебного конфигурационного языка в JSON. Вариант 24."""

import json
import sys

import pyparsing as pp


def make_dict(pairs):
    """Собирает словарь из пар и проверяет, что ключи не повторяются."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Ключ {key} встречается дважды")
        result[key] = value
    return result


def calculate(tokens):
    """Вычисляет цепочку операций одного приоритета слева направо."""
    result = tokens[0]
    for i in range(1, len(tokens), 2):
        operation = tokens[i]
        number = tokens[i + 1]
        if operation == "+":
            result += number
        elif operation == "-":
            result -= number
        else:
            result *= number
    return result


def make_expression(name, number, constants):
    """Задаёт правила для выражений, скобок и функций."""
    def lookup(tokens):
        """Находит значение по имени."""
        key = tokens[0]
        if key not in constants:
            raise ValueError(f"Константа {key} не объявлена")
        return constants[key]

    reference = name.copy().set_parse_action(lookup)
    expr = pp.Forward()
    left = pp.Suppress("(")
    right = pp.Suppress(")")
    wrapped = pp.Suppress("?(") - expr - right
    group = left - expr - right

    absolute = pp.Suppress("abs") + left - expr - right
    absolute.set_parse_action(lambda t: abs(t[0]))
    args = pp.DelimitedList(expr, min=2)
    minimum = pp.Suppress("min") + left - args - right
    minimum.set_parse_action(lambda t: min(t))

    atom = number | pp.common.integer | absolute | minimum
    atom = atom | reference | group | wrapped
    negative = pp.Suppress("-") - atom
    negative.set_parse_action(lambda t: -t[0])
    factor = atom | negative

    product = factor + pp.ZeroOrMore("*" - factor)
    product.set_parse_action(calculate)
    total = product + pp.ZeroOrMore(pp.one_of("+ -") - product)
    expr <<= total.set_parse_action(calculate)
    return wrapped


def convert(text):
    """Разбирает всю конфигурацию и возвращает её значение."""
    constants = {}

    def save(tokens):
        """Запоминает константу для следующих выражений."""
        key, value = tokens
        if key in constants:
            raise ValueError(f"Константа {key} уже объявлена")
        constants[key] = value

    name = pp.Regex(r"[a-zA-Z][_a-zA-Z0-9]*")
    number = pp.Regex(r"0[xX][0-9a-fA-F]+")
    number.set_parse_action(lambda t: int(t[0], 16))

    value = pp.Forward()
    pair = pp.Group(name - pp.Suppress(":") - value)
    fields = pp.DelimitedList(pair, allow_trailing_delim=True)
    dictionary = pp.Suppress("$[") + pp.Optional(fields) + pp.Suppress("]")
    dictionary.set_parse_action(make_dict)
    value <<= number | dictionary | make_expression(name, number, constants)

    declaration = name - pp.Suppress(":=") - value - pp.Suppress(";")
    declaration.set_parse_action(save)
    program = pp.ZeroOrMore(pp.Suppress(declaration)) + value

    try:
        return program.parse_string(text, parse_all=True)[0]
    except pp.ParseBaseException as error:
        place = f"строка {error.lineno}, столбец {error.col}"
        raise ValueError(f"Ошибка синтаксиса ({place})") from None
    except TypeError:
        raise ValueError("Вычисления возможны только с числами") from None
    except RecursionError:
        raise ValueError("Слишком много уровней вложенности") from None


def main():
    """Читает текст из stdin и выводит JSON или сообщение об ошибке."""
    try:
        result = convert(sys.stdin.read())
        print(json.dumps(result, indent=4))
    except ValueError as error:
        print(error, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
