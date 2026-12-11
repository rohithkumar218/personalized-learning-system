from typing import TypedDict


class ExerciseSeed(TypedDict):
    prompt: str
    options: list[str]
    correct_option_index: int
    explanation: str


class LessonSupplement(TypedDict):
    example_code: str
    real_world_application: str
    exercise: ExerciseSeed


LESSON_SUPPLEMENTS: dict[str, LessonSupplement] = {
    "algorithmic-thinking": {
        "example_code": (
            "values = [7, 3, 9]\n"
            "largest = values[0]\n"
            "for value in values[1:]:\n"
            "    if value > largest:\n"
            "        largest = value\n"
            "print(largest)"
        ),
        "real_world_application": (
            "A delivery estimate can be described as steps: read the route distances, "
            "add them in order, then report the total. Writing the steps first makes "
            "it possible to test the plan with a short route before coding."
        ),
        "exercise": {
            "prompt": "What does the example print?",
            "options": ["3", "7", "9", "It raises an error"],
            "correct_option_index": 2,
            "explanation": (
                "The loop compares each remaining value with the current largest value "
                "and finishes with 9."
            ),
        },
    },
    "decompose-problems": {
        "example_code": (
            "def average(scores):\n"
            "    if not scores:\n"
            "        return None\n"
            "    total = sum(scores)\n"
            "    return total / len(scores)\n"
            "\n"
            "print(average([80, 90]))"
        ),
        "real_world_application": (
            "A score-reporting feature can be split into input validation, score "
            "aggregation, and formatting. Each part can be tested independently, "
            "including the empty-score case."
        ),
        "exercise": {
            "prompt": "Which ordering best separates a score report into clear tasks?",
            "options": [
                "Format output, validate input, then calculate",
                "Validate input, calculate the result, then format output",
                "Calculate and format inside one repeated loop",
                "Format the input before deciding what the result means",
            ],
            "correct_option_index": 1,
            "explanation": (
                "Validate first, transform valid input into a result, and then format "
                "that result for display."
            ),
        },
    },
    "algorithm-efficiency": {
        "example_code": (
            "def contains_duplicate(values):\n"
            "    seen = set()\n"
            "    for value in values:\n"
            "        if value in seen:\n"
            "            return True\n"
            "        seen.add(value)\n"
            "    return False"
        ),
        "real_world_application": (
            "When checking a large import for repeated identifiers, tracking observed "
            "IDs in a set avoids comparing every pair of records. The one-pass design "
            "grows roughly in proportion to the input size."
        ),
        "exercise": {
            "prompt": "For n input values, how does the set-based duplicate check grow on average?",
            "options": ["Roughly O(1)", "Roughly O(log n)", "Roughly O(n)", "Roughly O(n squared)"],
            "correct_option_index": 2,
            "explanation": (
                "The function visits each value once; set membership is average-case "
                "constant time, so total work grows roughly with n."
            ),
        },
    },
    "variables-values": {
        "example_code": (
            "score = 4\n"
            "score = score + 3\n"
            "bonus = 2\n"
            "total = score + bonus"
        ),
        "real_world_application": (
            "A quiz summary can keep separate names for a learner's raw score, bonus "
            "points, and final total. Clear names make the calculation easier to audit."
        ),
        "exercise": {
            "prompt": "What value is stored in total after these assignments?",
            "options": ["4", "7", "9", "11"],
            "correct_option_index": 2,
            "explanation": "The reassigned score is 7, and adding the bonus of 2 gives 9.",
        },
    },
    "types-and-conversion": {
        "example_code": (
            'raw_points = "24"\n'
            "points = int(raw_points) + 6\n"
            "print(points)"
        ),
        "real_world_application": (
            "Web forms deliver text even when a learner enters a number. Convert the "
            "text only after validating it, and report malformed values rather than "
            "silently treating them as a valid score."
        ),
        "exercise": {
            "prompt": 'What does int("24") + 6 evaluate to?',
            "options": ["24", "30", '"246"', "A ValueError"],
            "correct_option_index": 1,
            "explanation": (
                'int("24") creates the integer 24, so integer addition produces 30.'
            ),
        },
    },
    "collections-mutability": {
        "example_code": (
            "first = [2]\n"
            "second = first\n"
            "second.append(3)\n"
            "print(first, second)"
        ),
        "real_world_application": (
            "Two components that share the same list of selected lessons will both "
            "observe an in-place update. Make a copy when a component needs an "
            "independent snapshot."
        ),
        "exercise": {
            "prompt": "What is printed by the example?",
            "options": [
                "[2] [2, 3]",
                "[2, 3] [2, 3]",
                "[2] [2]",
                "None [2, 3]",
            ],
            "correct_option_index": 1,
            "explanation": (
                "Both names reference the same list, so appending through second also "
                "changes the list visible through first."
            ),
        },
    },
    "conditions-branching": {
        "example_code": (
            "score = 70\n"
            "if score >= 80:\n"
            '    result = "strong"\n'
            "elif score >= 60:\n"
            '    result = "developing"\n'
            "else:\n"
            '    result = "needs practice"'
        ),
        "real_world_application": (
            "A course can choose a feedback message based on a learner's score band. "
            "Explicit branches ensure boundary scores receive a deliberate result."
        ),
        "exercise": {
            "prompt": 'What value is assigned to result when score is 70?',
            "options": ["strong", "developing", "needs practice", "No branch runs"],
            "correct_option_index": 1,
            "explanation": (
                "70 is below 80 but is at least 60, so the elif branch assigns "
                '"developing".'
            ),
        },
    },
    "compound-conditions": {
        "example_code": (
            "age = 16\n"
            "attendance = 0.9\n"
            "eligible = 13 <= age <= 17 and attendance >= 0.8"
        ),
        "real_world_application": (
            "A learning activity may require both an age range and a minimum "
            "attendance rate. Keeping each rule visible makes policy changes easier "
            "to review."
        ),
        "exercise": {
            "prompt": "With age 16 and attendance 0.9, what is eligible?",
            "options": ["True", "False", "0.9", "The expression is invalid Python"],
            "correct_option_index": 0,
            "explanation": (
                "Age 16 is in the inclusive range 13 through 17, and 0.9 is at least "
                "0.8, so both conditions are true."
            ),
        },
    },
    "validation-guard-clauses": {
        "example_code": (
            "def record_score(score):\n"
            "    if not 0 <= score <= 100:\n"
            '        raise ValueError("score must be between 0 and 100")\n'
            "    return score"
        ),
        "real_world_application": (
            "An assessment API should reject an out-of-range score before storing "
            "anything. A guard clause makes the validity rule explicit and prevents "
            "invalid input from reaching later calculations."
        ),
        "exercise": {
            "prompt": "What happens when record_score(-1) is called?",
            "options": [
                "It returns -1",
                "It returns 0",
                "It raises ValueError before returning",
                "It changes the score to 100",
            ],
            "correct_option_index": 2,
            "explanation": (
                "The guard detects that -1 is outside the inclusive 0–100 range and "
                "raises ValueError."
            ),
        },
    },
    "for-loops-range": {
        "example_code": (
            "total = 0\n"
            "for number in range(2, 5):\n"
            "    total += number\n"
            "print(total)"
        ),
        "real_world_application": (
            "A report can process a known range of lesson positions or iterate "
            "directly over each lesson. Use range when an index or a specific integer "
            "sequence is part of the task."
        ),
        "exercise": {
            "prompt": "What does the example print?",
            "options": ["5", "6", "9", "14"],
            "correct_option_index": 2,
            "explanation": "range(2, 5) yields 2, 3, and 4; their sum is 9.",
        },
    },
    "while-loop-control": {
        "example_code": (
            "attempts = 0\n"
            "while attempts < 3:\n"
            "    attempts += 1\n"
            "print(attempts)"
        ),
        "real_world_application": (
            "A retry workflow can repeat while attempts remain, incrementing the "
            "counter on every try. A clear stopping condition prevents an accidental "
            "infinite loop."
        ),
        "exercise": {
            "prompt": "What value is printed after the loop?",
            "options": ["2", "3", "4", "The loop never ends"],
            "correct_option_index": 1,
            "explanation": (
                "The counter increases from 0 to 3; once it is 3, the condition is "
                "false and the loop stops."
            ),
        },
    },
    "nested-iteration-patterns": {
        "example_code": (
            "rows = 2\n"
            "columns = 3\n"
            "pairs = [(row, column) for row in range(rows)\n"
            "         for column in range(columns)]\n"
            "print(len(pairs))"
        ),
        "real_world_application": (
            "A timetable can represent every row-and-column slot with nested "
            "iteration. For large lookups, a set or dictionary may avoid repeatedly "
            "scanning all pairs."
        ),
        "exercise": {
            "prompt": "How many row-column pairs are produced?",
            "options": ["2", "3", "5", "6"],
            "correct_option_index": 3,
            "explanation": "Each of 2 rows pairs with 3 columns, producing 2 × 3 = 6 pairs.",
        },
    },
    "function-fundamentals": {
        "example_code": (
            "def greet(name):\n"
            '    return f"Hello, {name}!"\n'
            "\n"
            'message = greet("Ada")\n'
            "print(message)"
        ),
        "real_world_application": (
            "A reusable greeting function can format the same welcome message for "
            "each learner while keeping the name as an explicit input."
        ),
        "exercise": {
            "prompt": 'What is stored in message after greet("Ada")?',
            "options": ["None", "Hello, name!", "Hello, Ada!", "Ada"],
            "correct_option_index": 2,
            "explanation": (
                'The function returns the formatted string "Hello, Ada!" to its caller.'
            ),
        },
    },
    "parameters-and-return-values": {
        "example_code": (
            "def double(value):\n"
            "    return value * 2\n"
            "\n"
            "result = double(4)"
        ),
        "real_world_application": (
            "A score conversion function can accept a raw value and return a "
            "normalized value. Returning the result lets another function test or "
            "display it without depending on printed output."
        ),
        "exercise": {
            "prompt": "What value is stored in result?",
            "options": ["2", "4", "6", "8"],
            "correct_option_index": 3,
            "explanation": "The call passes 4 as value, and the function returns 4 × 2 = 8.",
        },
    },
    "function-composition-scope": {
        "example_code": (
            "def normalize(score, maximum):\n"
            "    return score / maximum\n"
            "\n"
            "def as_percent(score, maximum):\n"
            "    return normalize(score, maximum) * 100"
        ),
        "real_world_application": (
            "An assessment pipeline can normalize a raw mark and then format the "
            "percentage. Passing values through function returns keeps each step "
            "testable and avoids hidden global state."
        ),
        "exercise": {
            "prompt": "What does as_percent(15, 20) return?",
            "options": ["15", "20", "75", "300"],
            "correct_option_index": 2,
            "explanation": "normalize returns 15 / 20 = 0.75, which becomes 75 after multiplying by 100.",
        },
    },
    "classes-and-objects": {
        "example_code": (
            "class Learner:\n"
            "    def __init__(self, name):\n"
            "        self.name = name\n"
            "\n"
            'student = Learner("Mina")'
        ),
        "real_world_application": (
            "A learner object can keep related learner state together, while two "
            "instances retain different names. Use a class when state and its related "
            "operations belong together."
        ),
        "exercise": {
            "prompt": 'What is student.name after Learner("Mina") is created?',
            "options": ["Learner", "self", "Mina", "None"],
            "correct_option_index": 2,
            "explanation": (
                "The constructor assigns the supplied name to the new instance's "
                "name attribute."
            ),
        },
    },
    "methods-and-encapsulation": {
        "example_code": (
            "class Progress:\n"
            "    def __init__(self):\n"
            "        self.completed = 0\n"
            "\n"
            "    def complete_one(self):\n"
            "        self.completed += 1"
        ),
        "real_world_application": (
            "A progress object can expose a focused operation for completing a lesson "
            "instead of letting unrelated code update its internal count in several "
            "different ways."
        ),
        "exercise": {
            "prompt": "Which value does progress.completed have after complete_one() is called once?",
            "options": ["-1", "0", "1", "None"],
            "correct_option_index": 2,
            "explanation": (
                "The method increments the instance attribute from 0 to 1."
            ),
        },
    },
    "composition-inheritance": {
        "example_code": (
            "class Course:\n"
            "    def __init__(self, lessons):\n"
            "        self.lessons = lessons\n"
            "\n"
            "course = Course([\"Variables\", \"Functions\"])"
        ),
        "real_world_application": (
            "A course contains lesson objects that can be reused by other courses. "
            "This is composition: the course collaborates with lessons rather than "
            "pretending to be a specialized kind of lesson."
        ),
        "exercise": {
            "prompt": "What is the clearest relationship between Course and its lessons?",
            "options": [
                "Course inherits from every lesson",
                "Course contains a collection of lessons",
                "Each lesson must inherit from Course",
                "Course and lesson must share one global list",
            ],
            "correct_option_index": 1,
            "explanation": (
                "A course groups lesson objects, which is a composition relationship."
            ),
        },
    },
    "lists-and-dictionaries": {
        "example_code": (
            'lessons = ["Variables", "Loops", "Functions"]\n'
            'scores = {"learner-1": 82}\n'
            "print(lessons[1], scores.get(\"missing\"))"
        ),
        "real_world_application": (
            "Use a list to preserve the order of lessons in a course and a dictionary "
            "to retrieve a score by learner identifier. The dictionary get method "
            "lets code handle a missing key deliberately."
        ),
        "exercise": {
            "prompt": "What does the example print?",
            "options": [
                "Loops None",
                "Variables 82",
                "Functions missing",
                "An IndexError",
            ],
            "correct_option_index": 0,
            "explanation": (
                "Index 1 selects Loops, and get returns None for a key that is absent."
            ),
        },
    },
    "iterate-collections": {
        "example_code": (
            "scores = [55, 72, 91]\n"
            "passing = [score for score in scores if score >= 60]\n"
            "print(passing)"
        ),
        "real_world_application": (
            "A course report can build a separate list of learners who meet a "
            "threshold while preserving the original score list for other analysis."
        ),
        "exercise": {
            "prompt": "What is stored in passing?",
            "options": ["[55]", "[72, 91]", "[55, 72, 91]", "[]"],
            "correct_option_index": 1,
            "explanation": "Only 72 and 91 meet the inclusive score threshold of 60.",
        },
    },
    "choosing-data-structures": {
        "example_code": (
            "completed = {\"variables\", \"loops\"}\n"
            'print("loops" in completed)'
        ),
        "real_world_application": (
            "A set is useful when tracking unique completed lesson identifiers and "
            "checking membership repeatedly. A list remains a better fit when order "
            "or duplicates are meaningful."
        ),
        "exercise": {
            "prompt": "Which structure best supports repeated membership checks for unique lesson slugs?",
            "options": ["A set", "A tuple with duplicates", "A string", "A list of formatted sentences"],
            "correct_option_index": 0,
            "explanation": (
                "A set stores unique values and provides efficient average-case "
                "membership checks."
            ),
        },
    },
}
