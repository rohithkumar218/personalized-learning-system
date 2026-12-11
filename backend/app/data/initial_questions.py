from typing import TypedDict


class QuestionSeed(TypedDict):
    question_key: str
    topic_slug: str
    topic_name: str
    difficulty: str
    marks: int
    question_text: str
    options: list[str]
    correct_option_index: int
    explanation: str


INITIAL_ASSESSMENT = {
    "slug": "python-fundamentals-diagnostic",
    "title": "Python Programming Fundamentals Diagnostic",
    "instructions": (
        "Answer each question based on what you know today. This diagnostic is not graded "
        "for a course certificate; it helps shape a learning path around your current skills."
    ),
}

_TOPICS = [
    (
        "programming-fundamentals",
        "Programming fundamentals",
        [
            (
                "easy",
                "What is an algorithm?",
                [
                    "A finite set of steps for solving a problem",
                    "A specific programming language",
                    "A computer's physical memory",
                    "A type of error message",
                ],
                0,
                "An algorithm is a clear sequence of steps that transforms input into a solution.",
            ),
            (
                "easy",
                "What does a Python interpreter do when it runs a program?",
                [
                    "Reads and executes Python instructions",
                    "Physically repairs computer hardware",
                    "Converts every variable into a file",
                    "Automatically writes missing code",
                ],
                0,
                "The Python interpreter reads the program and executes its instructions.",
            ),
            (
                "medium",
                "What is printed by `print(2 + 3 * 2)`?",
                ["10", "12", "8", "7"],
                2,
                "Multiplication is evaluated before addition, so 2 + (3 * 2) is 8.",
            ),
            (
                "difficult",
                "Which expression evaluates to `True` in Python?",
                ["bool(0)", "3 < 2", "not []", "None is True"],
                2,
                "An empty list is falsy, so applying `not` to it produces `True`.",
            ),
        ],
    ),
    (
        "variables-and-data-types",
        "Variables and data types",
        [
            (
                "easy",
                "Which line assigns the integer value 12 to a variable named `count`?",
                ["count = 12", "12 = count", "int count(12)", "count == 12"],
                0,
                "The assignment operator `=` binds the value on its right to the variable on its left.",
            ),
            (
                "easy",
                "What is the type of the value `3.5`?",
                ["int", "float", "str", "bool"],
                1,
                "A numeric value with a decimal point is a `float` in Python.",
            ),
            (
                "medium",
                "What does `int(\"12\")` return?",
                ["The integer 12", "The string \"12\"", "The float 12.0", "An error for every string"],
                0,
                "`int()` converts a string containing a valid whole-number representation into an integer.",
            ),
            (
                "difficult",
                "After `items = [1, 2]`, what is the result of `items.append(3)`?",
                [
                    "It changes `items` to `[1, 2, 3]` and returns `None`",
                    "It returns a new list and leaves `items` unchanged",
                    "It changes `items` to `(1, 2, 3)`",
                    "It removes the value 2",
                ],
                0,
                "`append` mutates the list in place and returns `None`.",
            ),
        ],
    ),
    (
        "conditional-statements",
        "Conditional statements",
        [
            (
                "easy",
                "Which keyword begins a conditional branch in Python?",
                ["if", "when", "case", "then"],
                0,
                "Python uses `if` to evaluate a condition and choose whether to run a block.",
            ),
            (
                "easy",
                "When is an `else` block run?",
                [
                    "When the preceding `if` and `elif` conditions were all false",
                    "Every time before an `if` block",
                    "Only when the program starts",
                    "Only when a loop reaches its final iteration",
                ],
                0,
                "`else` provides the fallback branch when no preceding condition in the chain is true.",
            ),
            (
                "medium",
                "What does `elif` allow you to do?",
                [
                    "Check another condition if earlier conditions were false",
                    "Repeat a block until a condition changes",
                    "Define a function",
                    "Exit the current program",
                ],
                0,
                "`elif` means “else if” and adds another condition to an `if`/`else` chain.",
            ),
            (
                "difficult",
                "What is printed by `x = 7; print(\"yes\" if 5 < x < 10 else \"no\")`?",
                ["yes", "no", "True", "A syntax error"],
                0,
                "Python supports chained comparisons; both `5 < 7` and `7 < 10` are true.",
            ),
        ],
    ),
    (
        "loops",
        "Loops",
        [
            (
                "easy",
                "What does a `for` loop commonly iterate over in Python?",
                [
                    "Items in an iterable such as a list or range",
                    "Only numbers stored in global variables",
                    "Only lines in a function",
                    "The computer's memory addresses",
                ],
                0,
                "A `for` loop takes values one at a time from an iterable.",
            ),
            (
                "easy",
                "Which values are produced by `range(3)`?",
                ["0, 1, 2", "1, 2, 3", "0, 1, 2, 3", "3 only"],
                0,
                "`range(3)` starts at zero and stops before three, producing 0, 1, and 2.",
            ),
            (
                "medium",
                "What does `break` do inside a loop?",
                [
                    "Immediately exits the nearest enclosing loop",
                    "Skips only the current iteration",
                    "Restarts the loop from its first value",
                    "Pauses the whole Python interpreter",
                ],
                0,
                "`break` exits the nearest enclosing loop; `continue` skips to its next iteration.",
            ),
            (
                "difficult",
                "How many times does `total += 1` run in `for a in range(2): for b in range(3): total += 1`?",
                ["5", "6", "3", "2"],
                1,
                "The inner loop runs three times for each of the two outer iterations, for 2 × 3 = 6 runs.",
            ),
        ],
    ),
    (
        "functions",
        "Functions",
        [
            (
                "easy",
                "Which keyword is used to define a named function in Python?",
                ["def", "func", "function", "make"],
                0,
                "A Python function definition begins with `def`, followed by its name and parameters.",
            ),
            (
                "easy",
                "What does a function return if it reaches its end without a `return` statement?",
                ["None", "0", "False", "An automatic error"],
                0,
                "A Python function that does not explicitly return a value returns `None`.",
            ),
            (
                "medium",
                "Given `def greet(name=\"friend\"): return name`, what does `greet()` return?",
                ["\"friend\"", "\"name\"", "None", "A missing-argument error"],
                0,
                "The default argument is used when the caller does not provide `name`.",
            ),
            (
                "difficult",
                "What does `*args` collect in a Python function definition?",
                [
                    "Extra positional arguments in a tuple",
                    "Extra keyword arguments in a dictionary",
                    "All local variables in a list",
                    "The function's return value",
                ],
                0,
                "`*args` collects additional positional arguments into a tuple; `**kwargs` collects keyword arguments.",
            ),
        ],
    ),
    (
        "object-oriented-programming",
        "Object-oriented programming",
        [
            (
                "easy",
                "What does a class define in object-oriented programming?",
                [
                    "A blueprint for creating objects",
                    "A loop that runs forever",
                    "A file containing only numbers",
                    "A rule that prevents all errors",
                ],
                0,
                "A class describes the attributes and behavior that its instances can have.",
            ),
            (
                "easy",
                "In an instance method, what does the conventional first parameter `self` refer to?",
                [
                    "The instance the method was called on",
                    "The parent class in every inheritance tree",
                    "The return value of the method",
                    "A Python keyword that must never be renamed",
                ],
                0,
                "`self` is the conventional name for the current instance passed to an instance method.",
            ),
            (
                "medium",
                "What is inheritance used for?",
                [
                    "Creating a class that can reuse or extend another class's behavior",
                    "Turning a string into an integer",
                    "Repeating a block a fixed number of times",
                    "Removing an object from memory immediately",
                ],
                0,
                "Inheritance lets a subclass reuse and specialize behavior from a parent class.",
            ),
            (
                "difficult",
                "What does `class Dog(Animal):` indicate?",
                [
                    "Dog is defined as a subclass of Animal",
                    "Animal is created from an instance named Dog",
                    "Dog and Animal become the same object",
                    "Dog cannot define its own methods",
                ],
                0,
                "Listing `Animal` in the class bases makes `Dog` inherit from `Animal`.",
            ),
        ],
    ),
    (
        "basic-data-structures",
        "Basic data structures",
        [
            (
                "easy",
                "Which description best matches a Python list?",
                [
                    "An ordered, mutable collection",
                    "An unordered collection that cannot change",
                    "A key-value mapping only",
                    "A collection that stores exactly one item",
                ],
                0,
                "Lists preserve item order and support operations that add, remove, or replace items.",
            ),
            (
                "easy",
                "Which structure stores values that are accessed by keys?",
                ["Dictionary", "Tuple", "Set", "Range"],
                0,
                "A dictionary maps unique keys to values, for example `{\"name\": \"Ari\"}`.",
            ),
            (
                "medium",
                "What happens when you create `set([2, 2, 3])`?",
                [
                    "A set containing the distinct values 2 and 3",
                    "A list containing all three values",
                    "A dictionary with keys 2 and 3",
                    "An error because sets require unique input",
                ],
                0,
                "A set keeps unique elements, so duplicate values are removed.",
            ),
            (
                "difficult",
                "A stack follows which order when removing the most recently added item?",
                ["Last in, first out", "First in, first out", "Alphabetical order", "Random order"],
                0,
                "A stack is LIFO: the last item pushed is the first item popped.",
            ),
        ],
    ),
]


def build_initial_questions() -> list[QuestionSeed]:
    questions: list[QuestionSeed] = []
    for topic_slug, topic_name, topic_questions in _TOPICS:
        for index, (difficulty, question, options, answer_index, explanation) in enumerate(
            topic_questions,
            start=1,
        ):
            questions.append(
                {
                    "question_key": f"{topic_slug}-{index:02d}",
                    "topic_slug": topic_slug,
                    "topic_name": topic_name,
                    "difficulty": difficulty,
                    "marks": 2 if difficulty == "difficult" else 1,
                    "question_text": question,
                    "options": options,
                    "correct_option_index": answer_index,
                    "explanation": explanation,
                }
            )
    return questions
