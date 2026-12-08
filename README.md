# Домашняя контрольная работа. Транслятор конфигураций

РТУ МИРЭА · Конфигурационное управление · вариант № 14

Выполнил Копылов Иван Алексеевич, группа УНБО-04-25. Москва, 2026.

[Публичный репозиторий решения](https://github.com/hulumulq/config-management-dkr)

## Назначение

Транслятор читает учебный конфигурационный язык из стандартного ввода
и записывает TOML в указанный файл. Lark разбирает исходный текст
по LALR-грамматике. Транслятор вычисляет константы, проверяет значения
и формирует TOML. При ошибке программа пишет сообщение в stderr
и возвращает ненулевой код. При ошибке преобразования прежний файл
сохраняется.

## Запуск и проверка

Нужен Python 3.11 или новее. Сборка не требуется.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
./run.sh --help
make test PYTHON=python
```

Ключ `-o` или `--output` обязателен. Он задаёт путь файла TOML в уже
существующем каталоге. Вход читается в UTF-8. Успех даёт код 0,
ошибка преобразования или записи — 1, ошибка аргументов — 2.

## Язык

Число — десятичное целое с необязательным знаком. Ведущие нули
запрещены, кроме самого нуля. Имена имеют вид `[_a-zA-Z][_a-zA-Z0-9]*`.
Массив записывается в фигурных скобках, элементы разделяются точкой.
Последняя точка необязательна. Поддерживаются пустые и вложенные массивы.

Объявление имеет вид `const имя = значение`. Имена уникальны,
ссылки разрешаются на ранее объявленные константы. В TOML объявления
становятся одноимёнными ключами. Если вход содержит единственное
значение без объявления, оно записывается под ключом `value`.

Выражение записывается постфиксно в `^(...)`. Операнды кладутся
на стек. Операция снимает правый, затем левый операнд и кладёт
результат обратно. Поддерживаются `+`, `-` и `pow()`.
Например, `^(base 3 pow() 1 -)` означает `base³ − 1`.
Арифметика работает с целыми int64. Степень неотрицательна.
Выражение должно оставить ровно одно значение.

```text
const base = +2
const values = { {0. -1.}. ^(base 3 pow() 1 -). {}. }
```

```toml
base = 2
values = [[0, -1], 7, []]
```

## Три полных примера

### Телеметрия

Интервалы опроса, пороги и вложенный массив смещений.

```sh
./run.sh -o /tmp/telemetry.toml < examples/telemetry.conf
cat /tmp/telemetry.toml
```

Полный вход из `examples/telemetry.conf`.

```text
const base_sample_ms = 50
const burst_sample_ms = ^(base_sample_ms 2 pow())
const thresholds = { +15. 22. ^(22 8 +). }
const offsets = { {-2. 0.}. {2. ^(2 3 +).}. }
```

Полный результат TOML.

```toml
base_sample_ms = 50
burst_sample_ms = 2500
thresholds = [15, 22, 30]
offsets = [[-2, 0], [2, 5]]
```

### Склад

Расчёт ёмкости склада и остатки по зонам.

```sh
./run.sh -o /tmp/warehouse.toml < examples/warehouse.conf
cat /tmp/warehouse.toml
```

Полный вход из `examples/warehouse.conf`.

```text
const bins_per_aisle = 12
const aisle_count = 8
const capacity_target = ^(bins_per_aisle 2 pow() aisle_count -)
const stock_by_zone = { {2. 0. 12.}. {3. 1. 10.}. {}. }
```

Полный результат TOML.

```toml
bins_per_aisle = 12
aisle_count = 8
capacity_target = 136
stock_by_zone = [[2, 0, 12], [3, 1, 10], []]
```

### Графика

Размер текстуры, координаты начала и глубины слоёв.

```sh
./run.sh -o /tmp/graphics.toml < examples/graphics.conf
cat /tmp/graphics.toml
```

Полный вход из `examples/graphics.conf`.

```text
const grid_base = 4
const texture_size = ^(grid_base 4 pow())
const origin = { -10. 0. }
const layer_depths = { ^(grid_base 1 -). 0. ^(grid_base 4 +). }
```

Полный результат TOML.

```toml
grid_base = 4
texture_size = 256
origin = [-10, 0]
layer_depths = [3, 0, 8]
```

## Примеры ошибок

Пропущена точка между элементами массива. Код завершения 1.

```sh
printf '%s\n' 'const invalid = {1 2}' |
    ./run.sh -o /tmp/invalid.toml
```

```text
Ошибка: Синтаксическая ошибка, строка 1, столбец 20.
const invalid = {1 2}
                   ^
```

Имя константы ещё не объявлено. Код завершения 1.

```sh
printf '%s\n' 'const invalid = ^(missing 1 +)' |
    ./run.sh -o /tmp/invalid.toml
```

```text
Ошибка: Строка 1: константа «missing» не определена.
```

## Код и история

- `src/language.lark` задаёт грамматику, `src/syntax.py` запускает
  синтаксический анализ.
- `src/compiler.py` разрешает имена, вычисляет выражения и пишет TOML.
- `src/main.py` принимает аргументы, читает stdin и заменяет файл.
- `stage-1` — грамматика, `stage-2` — вычисления и TOML,
  `stage-3` — CLI, три примера и проверка выхода через `tomllib`.

```sh
git log --oneline --decorate
git tag --list 'stage-*'
```
