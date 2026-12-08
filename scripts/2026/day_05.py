import re
from pathlib import Path


def parse_buttons(text: str) -> list[tuple]:
    """Parse button definitions from the puzzle input text."""
    buttons = []
    for content in re.findall(r"\[([^\]]+)\]", text):
        if content == "oct":
            buttons.append(("oct",))
        elif content == "bksp":
            buttons.append(("bksp",))
        elif content.startswith("*"):
            buttons.append(("mul", int(content[1:])))
        elif content.startswith("/"):
            buttons.append(("div", int(content[1:])))
        elif "->" in content:
            a, b = content.split("->")
            buttons.append(("replace", int(a), int(b)))
        else:
            buttons.append(("append", int(content)))
    return buttons


def apply_button(value: int, button: tuple) -> int:
    """Apply a single button press to a displayed value."""
    kind = button[0]
    if kind == "append":
        return button[1] if value == 0 else value * 10 + button[1]
    if kind == "mul":
        return value * button[1]
    if kind == "div":
        return value // button[1]
    if kind == "replace":
        return int(str(value).replace(str(button[1]), str(button[2])))
    if kind == "oct":
        return int(oct(value)[2:]) if value else 0
    if kind == "bksp":
        return value // 10
    return value


def solve_part1(text: str) -> int:
    """Sum of all distinct numbers reachable in at most 3 button presses."""
    buttons = parse_buttons(text)
    reachable = {0}
    current = {0}
    for _ in range(3):
        current = {apply_button(v, b) for v in current for b in buttons}
        reachable |= current
    return sum(reachable)


def solve_part2(text: str) -> int:
    """Sum of every distinct number reachable in any number of button presses.

    The screen displays at most four digits: if a button press would make the
    value exceed 9999, that press does nothing instead.
    """
    buttons = parse_buttons(text)
    reachable = {0}
    frontier = [0]
    while frontier:
        next_frontier = []
        for value in frontier:
            for button in buttons:
                new_value = apply_button(value, button)
                if new_value > 9999:
                    new_value = value  # screen too small: button does nothing
                if new_value not in reachable:
                    reachable.add(new_value)
                    next_frontier.append(new_value)
        frontier = next_frontier
    return sum(reachable)


def run_examples() -> None:
    example_input = "[9] [*9] [/2] [1->9] [oct] [bksp]"
    result = solve_part1(example_input)
    assert result == 4268, f"Expected 4268, got {result}"
    result2 = solve_part2(example_input)
    assert result2 == 35332647, f"Expected 35332647, got {result2}"


if __name__ == "__main__":
    run_examples()

    input_path = Path(__file__).parent.parent.parent / "data/2026/day_05.txt"
    text = input_path.read_text()
    print(f"Part 1: {solve_part1(text)}")
    print(f"Part 2: {solve_part2(text)}")
