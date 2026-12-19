#!/usr/bin/env python3
"""Seed the Programming (Software Development) domain with 25 courses.

This script creates platform-authored demonstration content for the
Programming domain. It is idempotent: re-running updates existing records
rather than duplicating them. All content is authored by AQVERA as
demonstration material — no external citations are claimed as verified.

Usage (from the backend directory):

    DATABASE_URL="sqlite:///./demo/demo.db" python scripts/seed_programming_courses.py
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

DEMO_DIR = BACKEND_DIR / "demo"
DEMO_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("DATABASE_URL", f"sqlite:///{DEMO_DIR / 'demo.db'}")

from sqlalchemy.orm import Session

from app.db.session import SessionLocal, engine
from app.models import base as models_base
from app.models.course import User, Course, Module, Lesson
from app.models.study import Topic
from app.services import course as course_service
from app.services import study as study_service
from app.schemas.course import CourseCreate, ModuleCreate, LessonCreate
from app.schemas.study import TopicCreate

DEMO_USER_EMAIL = "demo-student@aqvera.local"
DEMO_USER_PASSWORD = "DemoStudent123!"
DEMO_USER_NAME = "Demo Student"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_demo_user(db: Session) -> User:
    user = db.query(User).filter(User.email == DEMO_USER_EMAIL).first()
    if user is None:
        user = User(
            email=DEMO_USER_EMAIL,
            password_hash="$2b$12$demo.placeholder.hash.do.not.use.for.real.auth",
            full_name=DEMO_USER_NAME,
            is_active=True,
            email_verified=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def _ensure_course(
    db: Session,
    owner_id: int,
    course_code: str,
    title: str,
    subject_domain: str,
    difficulty_level: str,
    estimated_hours: float,
    prerequisites: str,
    learning_outcomes: str,
    resources: str,
) -> Course:
    course = (
        db.query(Course)
        .filter(Course.owner_id == owner_id, Course.course_code == course_code)
        .first()
    )
    if course is None:
        course_in = CourseCreate(
            title=title,
            course_code=course_code,
            subject_domain=subject_domain,
            difficulty_level=difficulty_level,
            estimated_hours=estimated_hours,
            prerequisites=prerequisites,
            learning_outcomes=learning_outcomes,
            teaching_format="self_paced",
            resources=resources,
            is_published=True,
        )
        course = course_service.create_course(db, course_in, owner_id)
    else:
        update_data = {
            "title": title,
            "course_code": course_code,
            "subject_domain": subject_domain,
            "difficulty_level": difficulty_level,
            "estimated_hours": estimated_hours,
            "prerequisites": prerequisites,
            "learning_outcomes": learning_outcomes,
            "teaching_format": "self_paced",
            "resources": resources,
            "is_published": True,
        }
        for field, value in update_data.items():
            setattr(course, field, value)
        db.add(course)
        db.commit()
        db.refresh(course)
    return course


def _ensure_module(
    db: Session,
    course_id: int,
    owner_id: int,
    title: str,
    description: str,
    order_index: int,
    estimated_hours: float,
) -> Module:
    existing = (
        db.query(Module)
        .filter(Module.course_id == course_id, Module.title == title)
        .first()
    )
    if existing:
        existing.description = description
        existing.order_index = order_index
        existing.estimated_hours = estimated_hours
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing
    module_in = ModuleCreate(
        title=title,
        description=description,
        order_index=order_index,
        estimated_hours=estimated_hours,
    )
    return course_service.create_module_for_course(db, course_id, module_in, owner_id)


def _ensure_topic(
    db: Session,
    course_id: int,
    owner_id: int,
    module_id: int,
    title: str,
    description: str,
    order_index: int,
) -> Topic:
    existing = (
        db.query(Topic)
        .filter(Topic.course_id == course_id, Topic.title == title)
        .first()
    )
    if existing:
        existing.description = description
        existing.module_id = module_id
        existing.order_index = order_index
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing
    topic_in = TopicCreate(title=title, description=description, order_index=order_index)
    return study_service.create_topic(db, topic_in, course_id)


def _ensure_lesson(
    db: Session,
    topic_id: int,
    owner_id: int,
    title: str,
    content: str,
    order_index: int,
    estimated_minutes: int,
) -> Lesson:
    existing = (
        db.query(Lesson)
        .filter(Lesson.topic_id == topic_id, Lesson.title == title)
        .first()
    )
    if existing:
        existing.content = content
        existing.order_index = order_index
        existing.estimated_minutes = estimated_minutes
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing
    lesson_in = LessonCreate(
        topic_id=topic_id,
        title=title,
        content=content,
        order_index=order_index,
        estimated_minutes=estimated_minutes,
        is_published=True,
    )
    return course_service.create_lesson(db, lesson_in, owner_id)


# ---------------------------------------------------------------------------
# Course catalog: (course_code, title, domain, level, hours, prereq, outcomes, resources, modules)
# Each module: (title, description, order_index, hours, topics)
# Each topic: (title, description, order_index, lessons)
# Each lesson: (title, content_md, order_index, minutes)
# ---------------------------------------------------------------------------

COURSES = []

# ===========================================================================
# PATH 1 — Programming Foundations
# ===========================================================================

COURSES.append({
    "code": "PRG101",
    "title": "Computational Thinking & Programming Fundamentals",
    "level": "beginner",
    "hours": 40.0,
    "prerequisites": "None. No prior programming experience required.",
    "outcomes": (
        "Break down problems into computational steps. "
        "Write programs using variables, conditionals, loops, and functions. "
        "Trace program execution and debug simple errors. "
        "Apply decomposition, abstraction, and algorithmic thinking."
    ),
    "resources": "Platform-authored demonstration content. No external textbook required.",
    "modules": [
        ("Module 1: Computational Thinking", "Decomposition, abstraction, patterns, algorithms.", 0, 8.0, [
            ("1.1 Problem Decomposition", "Breaking problems into smaller parts.", 0, [
                ("1.1.1 What Is Decomposition?", "# Decomposition\n\nDecomposition means breaking a complex problem into smaller, manageable parts. Each part can be solved independently, then combined into a complete solution.\n\n## Example: Making a Sandwich\n\nInstead of \"make a sandwich,\" decompose into:\n1. Get bread\n2. Get ingredients\n3. Spread condiments\n4. Assemble\n5. Cut and serve\n\nEach step is now simple enough to execute directly.\n\n## Exercises\n1. Decompose \"brush your teeth\" into 5 steps.\n2. Decompose \"make a cup of tea\" into steps.", 0, 15),
                ("1.1.2 From Decomposition to Algorithm", "# From Steps to Algorithm\n\nOnce a problem is decomposed, each step becomes an instruction in an algorithm. An algorithm is a precise, step-by-step procedure for solving a problem.\n\n## Properties of an Algorithm\n- Input: zero or more values\n- Output: at least one value\n- Definiteness: each step is precise\n- Finiteness: terminates after finite steps\n- Effectiveness: each step is doable\n\n## Exercises\n1. Write an algorithm for finding the largest of three numbers.\n2. Write an algorithm for converting Celsius to Fahrenheit.", 1, 20),
            ]),
            ("1.2 Abstraction and Pattern Recognition", "Focusing on essentials and finding commonalities.", 1, [
                ("1.2.1 Abstraction: Ignoring Irrelevant Details", "# Abstraction\n\nAbstraction means focusing on what is essential and ignoring irrelevant details.\n\n## Example: Driving a Car\n\nTo drive, you need to know: steering wheel, pedals, gears. You do NOT need to know: how the engine works, how the transmission shifts, how the tires are made.\n\n## Exercises\n1. List 3 abstractions you use daily.\n2. What details are hidden when you use a smartphone?", 0, 15),
                ("1.2.2 Pattern Recognition", "# Pattern Recognition\n\nPattern recognition means identifying similarities between problems or parts of problems.\n\n## Example\n\nThe algorithm for baking a cake and the algorithm for baking bread share a pattern: mix ingredients → heat → cool.\n\n## Exercises\n1. Find a pattern between sorting a list and searching a list.\n2. What pattern do all loops share?", 1, 20),
            ]),
        ]),
        ("Module 2: Variables, Conditionals, Loops", "Core programming constructs.", 1, 16.0, [
            ("2.1 Variables and Data Types", "Storing and naming data.", 0, [
                ("2.1.1 Variables and Assignment", "# Variables\n\nA variable is a named container for a value.\n\n```\nx = 5\nname = \"Ada\"\npi = 3.14159\n```\n\nVariables let you store, name, and reuse values.\n\n## Exercises\n1. Create variables for your name, age, and height.\n2. Swap the values of two variables using a third variable.", 0, 20),
                ("2.1.2 Data Types", "# Data Types\n\nCommon types: integer, float, string, boolean.\n\n## Exercises\n1. Identify the type of each value: 42, 3.14, \"hello\", true.\n2. What happens when you add a string and a number?", 1, 20),
            ]),
            ("2.2 Conditionals", "Making decisions in code.", 1, [
                ("2.2.1 If-Else Statements", "# Conditionals\n\nConditionals let your program make decisions.\n\n```\nif score >= 90:\n    grade = \"A\"\nelif score >= 80:\n    grade = \"B\"\nelse:\n    grade = \"C\"\n```\n\n## Exercises\n1. Write code to check if a number is positive, negative, or zero.\n2. Write code to determine if a year is a leap year.", 0, 25),
                ("2.2.2 Logical Operators", "# Logical Operators\n\nAND, OR, NOT let you combine conditions.\n\n## Exercises\n1. Check if a number is between 1 and 100.\n2. Check if a user is logged in AND has permission.", 1, 20),
            ]),
            ("2.3 Loops", "Repeating actions.", 2, [
                ("2.3.1 While Loops", "# While Loops\n\nRepeat while a condition is true.\n\n```\ncount = 0\nwhile count < 5:\n    print(count)\n    count += 1\n```\n\n## Exercises\n1. Print numbers 1 to 10.\n2. Sum numbers from 1 to 100.", 0, 25),
                ("2.3.2 For Loops", "# For Loops\n\nRepeat over a sequence or range.\n\n```\nfor i in range(5):\n    print(i)\n```\n\n## Exercises\n1. Print each character of a string.\n2. Find the sum of a list of numbers.", 1, 25),
            ]),
        ]),
        ("Module 3: Functions", "Reusable blocks of code.", 2, 16.0, [
            ("3.1 Defining and Calling Functions", "Creating reusable code blocks.", 0, [
                ("3.1.1 Function Basics", "# Functions\n\nA function is a named block of code that performs a task.\n\n```\ndef greet(name):\n    return \"Hello, \" + name\n\nresult = greet(\"Ada\")\n```\n\n## Exercises\n1. Write a function that doubles a number.\n2. Write a function that checks if a number is even.", 0, 20),
                ("3.1.2 Parameters and Return Values", "# Parameters and Returns\n\nFunctions take input (parameters) and produce output (return values).\n\n## Exercises\n1. Write a function that calculates the area of a circle.\n2. Write a function that finds the maximum of two numbers.", 1, 20),
            ]),
            ("3.2 Scope and Debugging", "Variable scope and error handling.", 1, [
                ("3.2.1 Local vs Global Scope", "# Scope\n\nVariables defined inside a function are local to that function.\n\n## Exercises\n1. Predict the output of a program with local and global variables.\n2. Fix a scope-related bug.", 0, 20),
                ("3.2.2 Debugging Simple Errors", "# Debugging\n\nSyntax errors, runtime errors, and logic errors. Read error messages and use print debugging.\n\n## Exercises\n1. Find and fix the syntax error in a broken program.\n2. Find and fix a logic error in a loop.", 1, 20),
            ]),
        ]),
    ],
})

COURSES.append({
    "code": "PRG102",
    "title": "C++ Programming Fundamentals",
    "level": "beginner",
    "hours": 60.0,
    "prerequisites": "Computational Thinking & Programming Fundamentals (PRG101) or equivalent.",
    "outcomes": (
        "Write C++ programs using variables, types, control flow, and functions. "
        "Understand compilation, linking, and object files. "
        "Use pointers and references safely. "
        "Manage dynamic memory with new/delete. "
        "Apply basic object-oriented principles in C++."
    ),
    "resources": "Platform-authored demonstration content. A C++ compiler (GCC, Clang, or MSVC) is recommended for exercises.",
    "modules": [
        ("Module 1: C++ Basics and Compilation", "Hello world, types, compilation model.", 0, 15.0, [
            ("1.1 Your First C++ Program", "# C++ Basics\n\n```cpp\n#include <iostream>\nint main() {\n    std::cout << \"Hello, World!\\n\";\n    return 0;\n}\n```\n\nCompile with `g++ main.cpp -o main` and run `./main`.", 0, 20),
            ("1.2 Types and Variables", "# Types\n\nint, double, char, bool, string. Type safety and explicit declarations.", 1, 20),
            ("1.3 Compilation and Linking", "# Build Process\n\nPreprocessing → Compilation → Assembly → Linking. Object files and executables.", 2, 20),
        ]),
        ("Module 2: Control Flow and Functions", "Conditionals, loops, functions in C++.", 1, 20.0, [
            ("2.1 Conditionals and Loops", "if/else, switch, for, while, do-while.", 0, 20),
            ("2.2 Functions in C++", "Function declarations, default parameters, overloads.", 1, 20),
        ]),
        ("Module 3: Pointers and Memory", "Pointers, references, dynamic memory.", 2, 25.0, [
            ("3.1 Pointers and References", "Address-of, dereference, references vs pointers.", 0, 25),
            ("3.2 Dynamic Memory", "new, delete, memory leaks, RAII introduction.", 1, 20),
        ]),
    ],
})

COURSES.append({
    "code": "PRG103",
    "title": "Object-Oriented Programming with C++",
    "level": "intermediate",
    "hours": 50.0,
    "prerequisites": "C++ Programming Fundamentals (PRG102).",
    "outcomes": (
        "Design classes with encapsulation, inheritance, and polymorphism. "
        "Use constructors, destructors, and operator overloading. "
        "Apply RAII for resource management. "
        "Write polymorphic code with virtual functions. "
        "Use the C++ Standard Library containers and algorithms."
    ),
    "resources": "Platform-authored demonstration content. C++17 or later compiler recommended.",
    "modules": [
        ("Module 1: Classes and Objects", "Class design, encapsulation, access specifiers.", 0, 15.0, [
            ("1.1 Class Definition", "class, struct, public/private/protected.", 0, 20),
            ("1.2 Constructors and Destructors", "Default, parameterized, copy constructors, destructors.", 1, 20),
        ]),
        ("Module 2: Inheritance and Polymorphism", "Class hierarchies, virtual functions, abstract classes.", 1, 20.0, [
            ("2.1 Inheritance", "Base and derived classes, access control.", 0, 20),
            ("2.2 Polymorphism", "Virtual functions, overriding, dynamic binding.", 1, 20),
        ]),
        ("Module 3: STL Containers and Algorithms", "vector, map, set, algorithms.", 2, 15.0, [
            ("3.1 Containers", "vector, list, map, set, unordered_map.", 0, 20),
            ("3.2 Algorithms", "sort, find, transform, accumulate.", 1, 20),
        ]),
    ],
})

# ===========================================================================
# PATH 2 — Programming Languages & Paradigms
# ===========================================================================

COURSES.append({
    "code": "PRG201",
    "title": "Python for General Software Development",
    "level": "beginner",
    "hours": 50.0,
    "prerequisites": "Computational Thinking & Programming Fundamentals (PRG101).",
    "outcomes": (
        "Write idiomatic Python programs using built-in data structures. "
        "Work with modules, packages, and virtual environments. "
        "Handle errors and exceptions. "
        "Read and write files. "
        "Use Python for general-purpose scripting and automation."
    ),
    "resources": "Platform-authored demonstration content. Python 3.10+ required. This course covers general-purpose programming, not machine learning or data science.",
    "modules": [
        ("Module 1: Python Syntax and Data Structures", "Lists, dicts, sets, tuples, strings.", 0, 15.0, [
            ("1.1 Python Basics", "Variables, types, print, input.", 0, 20),
            ("1.2 Collections", "list, dict, set, tuple, slicing.", 1, 20),
        ]),
        ("Module 2: Functions and Modules", "def, lambdas, imports, packages.", 1, 15.0, [
            ("2.1 Functions", "def, return, args, kwargs, scope.", 0, 20),
            ("2.2 Modules and Packages", "import, from, pip, venv.", 1, 20),
        ]),
        ("Module 3: Error Handling and I/O", "Exceptions, file reading/writing.", 2, 20.0, [
            ("3.1 Exceptions", "try/except/finally, custom exceptions.", 0, 20),
            ("3.2 File I/O", "open, read, write, with statement, CSV/JSON.", 1, 20),
        ]),
    ],
})

COURSES.append({
    "code": "PRG202",
    "title": "Programming Paradigms & Language Concepts",
    "level": "intermediate",
    "hours": 40.0,
    "prerequisites": "Python for General Software Development (PRG201) or equivalent.",
    "outcomes": (
        "Compare imperative, object-oriented, functional, and declarative paradigms. "
        "Understand type systems: static vs dynamic, strong vs weak. "
        "Explain compilation vs interpretation, JIT, and bytecode. "
        "Apply functional concepts: immutability, first-class functions, higher-order functions. "
        "Evaluate language features for task suitability."
    ),
    "resources": "Platform-authored demonstration content. Examples in Python, C++, JavaScript, and Haskell.",
    "modules": [
        ("Module 1: Paradigms Overview", "Imperative, OOP, functional, declarative.", 0, 15.0, [
            ("1.1 Imperative Programming", "Step-by-step state changes.", 0, 20),
            ("1.2 Object-Oriented Programming", "Objects, classes, messaging.", 1, 20),
            ("1.3 Functional Programming", "Pure functions, immutability, no side effects.", 2, 20),
        ]),
        ("Module 2: Type Systems and Execution Models", "Static/dynamic typing, compilation models.", 1, 15.0, [
            ("2.1 Type Systems", "Static vs dynamic, strong vs weak, type inference.", 0, 20),
            ("2.2 Execution Models", "Compiled, interpreted, JIT, bytecode, VM.", 1, 20),
        ]),
    ],
})

# ===========================================================================
# PATH 3 — Data Structures & Algorithms
# ===========================================================================

COURSES.append({
    "code": "PRG301",
    "title": "Data Structures",
    "level": "intermediate",
    "hours": 50.0,
    "prerequisites": "C++ Programming Fundamentals (PRG102) or Python for General Software Development (PRG201).",
    "outcomes": (
        "Implement and use arrays, linked lists, stacks, queues. "
        "Implement hash tables with collision resolution. "
        "Implement binary trees, binary search trees, heaps. "
        "Analyze time and space complexity of operations. "
        "Choose appropriate data structures for problems."
    ),
    "resources": "Platform-authored demonstration content. Implementations in C++ or Python.",
    "modules": [
        ("Module 1: Linear Structures", "Arrays, linked lists, stacks, queues.", 0, 20.0, [
            ("1.1 Arrays and Linked Lists", "Contiguous vs node-based storage.", 0, 20),
            ("1.2 Stacks and Queues", "LIFO and FIFO, array and linked implementations.", 1, 20),
        ]),
        ("Module 2: Hash Tables and Trees", "Hashing, collision resolution, BST.", 1, 20.0, [
            ("2.1 Hash Tables", "Hash functions, chaining, open addressing.", 0, 20),
            ("2.2 Trees and BST", "Binary trees, traversal, search, insert, delete.", 1, 20),
        ]),
        ("Module 3: Heaps and Graphs", "Priority queues, graph representations.", 2, 10.0, [
            ("3.1 Heaps", "Binary heap, heapify, priority queue.", 0, 20),
            ("3.2 Graph Representations", "Adjacency list, adjacency matrix.", 1, 20),
        ]),
    ],
})

COURSES.append({
    "code": "PRG302",
    "title": "Algorithms Design & Analysis",
    "level": "intermediate",
    "hours": 50.0,
    "prerequisites": "Data Structures (PRG301).",
    "outcomes": (
        "Analyze algorithms using Big-O notation. "
        "Implement sorting algorithms: bubble, insertion, merge, quick. "
        "Implement searching: linear, binary. "
        "Apply greedy algorithms and divide-and-conquer. "
        "Implement graph algorithms: BFS, DFS, Dijkstra."
    ),
    "resources": "Platform-authored demonstration content. Implementations in C++ or Python.",
    "modules": [
        ("Module 1: Complexity and Sorting", "Big-O, sorting algorithms.", 0, 20.0, [
            ("1.1 Big-O Notation", "Time and space complexity, worst/average/best case.", 0, 20),
            ("1.2 Sorting Algorithms", "Bubble, insertion, selection, merge, quick sort.", 1, 20),
        ]),
        ("Module 2: Searching and Graph Algorithms", "Linear/binary search, BFS/DFS, shortest path.", 1, 20.0, [
            ("2.1 Searching", "Linear search, binary search on sorted data.", 0, 20),
            ("2.2 Graph Algorithms", "BFS, DFS, Dijkstra's algorithm.", 1, 20),
        ]),
        ("Module 3: Algorithm Design Techniques", "Greedy, divide-and-conquer, dynamic programming intro.", 2, 10.0, [
            ("3.1 Greedy Algorithms", "Activity scheduling, coin change.", 0, 20),
            ("3.2 Divide and Conquer", "Merge sort, binary search, recursion tree.", 1, 20),
        ]),
    ],
})

COURSES.append({
    "code": "PRG303",
    "title": "Algorithmic Problem Solving",
    "level": "advanced",
    "hours": 40.0,
    "prerequisites": "Algorithms Design & Analysis (PRG302).",
    "outcomes": (
        "Solve competitive programming-style problems. "
        "Apply dynamic programming to optimization problems. "
        "Implement backtracking and branch-and-bound. "
        "Use two-pointer, sliding window, and greedy techniques. "
        "Analyze problem constraints and choose algorithms."
    ),
    "resources": "Platform-authored demonstration content. Practice on coding platforms recommended.",
    "modules": [
        ("Module 1: Dynamic Programming", "Memoization, tabulation, classic DP problems.", 0, 20.0, [
            ("1.1 DP Fundamentals", "Overlapping subproblems, optimal substructure.", 0, 20),
            ("1.2 Classic DP Problems", "Knapsack, LCS, coin change, longest path.", 1, 20),
        ]),
        ("Module 2: Advanced Techniques", "Backtracking, two-pointer, sliding window.", 1, 20.0, [
            ("2.1 Backtracking", "N-queens, Sudoku, permutation generation.", 0, 20),
            ("2.2 Two-Pointer and Sliding Window", "Array subarray problems, string problems.", 1, 20),
        ]),
    ],
})

# ===========================================================================
# PATH 4 — Frontend & Web Development
# ===========================================================================

COURSES.append({
    "code": "PRG401",
    "title": "HTML, CSS & Responsive Web Design",
    "level": "beginner",
    "hours": 40.0,
    "prerequisites": "None. Basic computer literacy required.",
    "outcomes": (
        "Write semantic HTML5 documents. "
        "Style pages with CSS selectors, box model, flexbox, grid. "
        "Build responsive layouts with media queries. "
        "Create accessible web content. "
        "Publish a static website."
    ),
    "resources": "Platform-authored demonstration content. A modern web browser and text editor required.",
    "modules": [
        ("Module 1: HTML5 Fundamentals", "Semantic markup, forms, media.", 0, 15.0, [
            ("1.1 HTML Structure", "Doctype, html, head, body, semantic tags.", 0, 20),
            ("1.2 Forms and Media", "input, form, img, video, audio.", 1, 20),
        ]),
        ("Module 2: CSS Styling", "Selectors, box model, layout.", 1, 15.0, [
            ("2.1 CSS Selectors and Box Model", "Type, class, ID selectors, margin/padding/border.", 0, 20),
            ("2.2 Flexbox and Grid", "Flex container, grid container, alignment.", 1, 20),
        ]),
        ("Module 3: Responsive Design", "Media queries, mobile-first, accessibility.", 2, 10.0, [
            ("3.1 Media Queries", "Breakpoints, responsive images.", 0, 20),
            ("3.2 Accessibility", "ARIA, semantic HTML, keyboard navigation.", 1, 20),
        ]),
    ],
})

COURSES.append({
    "code": "PRG402",
    "title": "JavaScript for Web Development",
    "level": "beginner",
    "hours": 50.0,
    "prerequisites": "HTML, CSS & Responsive Web Design (PRG401).",
    "outcomes": (
        "Write modern JavaScript (ES6+). "
        "Manipulate the DOM dynamically. "
        "Handle events and asynchronous operations. "
        "Fetch data from APIs with fetch/async-await. "
        "Debug JavaScript in browser dev tools."
    ),
    "resources": "Platform-authored demonstration content. Node.js optional for tooling.",
    "modules": [
        ("Module 1: JavaScript Language", "ES6+ syntax, arrow functions, modules.", 0, 20.0, [
            ("1.1 Modern JavaScript", "let/const, arrow functions, destructuring, spread.", 0, 20),
            ("1.2 DOM Manipulation", "querySelector, addEventListener, createElement.", 1, 20),
        ]),
        ("Module 2: Asynchronous JavaScript", "Promises, async/await, fetch API.", 1, 20.0, [
            ("2.1 Promises and async/await", "Promise chains, async functions, error handling.", 0, 20),
            ("2.2 Fetch API", "HTTP requests, JSON, error handling.", 1, 20),
        ]),
    ],
})

COURSES.append({
    "code": "PRG403",
    "title": "TypeScript & Modern Frontend Engineering",
    "level": "intermediate",
    "hours": 50.0,
    "prerequisites": "JavaScript for Web Development (PRG402).",
    "outcomes": (
        "Write type-safe TypeScript code. "
        "Configure TypeScript projects with tsconfig. "
        "Use interfaces, generics, and type guards. "
        "Integrate TypeScript with frontend build tools. "
        "Catch type errors before runtime."
    ),
    "resources": "Platform-authored demonstration content. TypeScript compiler (tsc) required.",
    "modules": [
        ("Module 1: TypeScript Core", "Types, interfaces, enums, generics.", 0, 25.0, [
            ("1.1 Static Typing", "Type annotations, inference, unions, intersections.", 0, 25),
            ("1.2 Interfaces and Generics", "Object shapes, reusable type parameters.", 1, 25),
        ]),
        ("Module 2: Tooling and Build", "tsconfig, compilation, bundlers.", 1, 25.0, [
            ("2.1 tsconfig.json", "Compiler options, strict mode, paths.", 0, 25),
            ("2.2 Build Integration", "webpack, vite, tsc in CI.", 1, 25),
        ]),
    ],
})

COURSES.append({
    "code": "PRG404",
    "title": "React Application Development",
    "level": "intermediate",
    "hours": 60.0,
    "prerequisites": "TypeScript & Modern Frontend Engineering (PRG403).",
    "outcomes": (
        "Build component-based React applications. "
        "Manage state with useState, useEffect, context. "
        "Handle forms and validation. "
        "Use React Router for navigation. "
        "Fetch and display API data."
    ),
    "resources": "Platform-authored demonstration content. Node.js and npm required.",
    "modules": [
        ("Module 1: React Fundamentals", "Components, JSX, props, state.", 0, 25.0, [
            ("1.1 Components and JSX", "Functional components, props, JSX syntax.", 0, 25),
            ("1.2 State and Effects", "useState, useEffect, lifecycle.", 1, 25),
        ]),
        ("Module 2: Advanced React", "Context, hooks, routing, forms.", 1, 35.0, [
            ("2.1 Context and Custom Hooks", "useContext, useReducer, custom hooks.", 0, 25),
            ("2.2 Routing and Forms", "React Router, controlled forms, validation.", 1, 35),
        ]),
    ],
})

# ===========================================================================
# PATH 5 — Backend Development & APIs
# ===========================================================================

COURSES.append({
    "code": "PRG501",
    "title": "Backend Development Fundamentals",
    "level": "intermediate",
    "hours": 50.0,
    "prerequisites": "Python for General Software Development (PRG201) or JavaScript for Web Development (PRG402).",
    "outcomes": (
        "Design server-side application architecture. "
        "Implement RESTful endpoints with proper HTTP methods. "
        "Handle request/response cycles, status codes, headers. "
        "Implement basic authentication and authorization. "
        "Structure backend code with separation of concerns."
    ),
    "resources": "Platform-authored demonstration content. Examples in Python/Flask or Node.js/Express.",
    "modules": [
        ("Module 1: Server Architecture", "Client-server model, HTTP, APIs.", 0, 20.0, [
            ("1.1 HTTP and REST", "Methods, status codes, headers, URLs.", 0, 20),
            ("1.2 Server Architecture", "MVC, separation of concerns, middleware.", 1, 20),
        ]),
        ("Module 2: API Development", "Routing, controllers, services.", 1, 30.0, [
            ("2.1 Routing and Controllers", "Route definitions, controller actions.", 0, 20),
            ("2.2 Authentication", "Session, token, JWT basics.", 1, 20),
        ]),
    ],
})

COURSES.append({
    "code": "PRG502",
    "title": "Server-Side Development with Node.js",
    "level": "intermediate",
    "hours": 60.0,
    "prerequisites": "JavaScript for Web Development (PRG402) and Backend Development Fundamentals (PRG501).",
    "outcomes": (
        "Build server applications with Node.js. "
        "Use Express.js for routing and middleware. "
        "Work with the event loop and non-blocking I/O. "
        "Connect to databases from Node.js. "
        "Deploy Node.js applications."
    ),
    "resources": "Platform-authored demonstration content. Node.js 18+ required.",
    "modules": [
        ("Module 1: Node.js Runtime", "Event loop, modules, file system.", 0, 25.0, [
            ("1.1 Node.js Basics", "require/import, events, streams, buffers.", 0, 25),
            ("1.2 File System and Path", "fs module, path operations.", 1, 25),
        ]),
        ("Module 2: Express.js", "Routing, middleware, error handling.", 1, 35.0, [
            ("2.1 Express Routing", "Router, route parameters, query strings.", 0, 25),
            ("2.2 Middleware and Error Handling", "Built-in and custom middleware, error handlers.", 1, 35),
        ]),
    ],
})

COURSES.append({
    "code": "PRG503",
    "title": "REST API Design & Development",
    "level": "intermediate",
    "hours": 50.0,
    "prerequisites": "Backend Development Fundamentals (PRG501).",
    "outcomes": (
        "Design RESTful APIs following constraints. "
        "Version APIs and document with OpenAPI/Swagger. "
        "Implement pagination, filtering, sorting. "
        "Handle content negotiation and media types. "
        "Test APIs with automated tools."
    ),
    "resources": "Platform-authored demonstration content. API testing tools (curl, Postman, or Insomnia) recommended.",
    "modules": [
        ("Module 1: REST Design Principles", "Constraints, resources, representations.", 0, 25.0, [
            ("1.1 REST Constraints", "Stateless, cacheable, uniform interface.", 0, 25),
            ("1.2 Resource Modeling", "URLs, HTTP methods, representations.", 1, 25),
        ]),
        ("Module 2: API Documentation and Testing", "OpenAPI, API testing.", 1, 25.0, [
            ("2.1 OpenAPI/Swagger", "API specification, documentation generation.", 0, 25),
            ("2.2 API Testing", "Unit, integration, contract tests for APIs.", 1, 25),
        ]),
    ],
})

# ===========================================================================
# PATH 6 — Databases & SQL
# ===========================================================================

COURSES.append({
    "code": "PRG601",
    "title": "SQL & Relational Database Fundamentals",
    "level": "beginner",
    "hours": 40.0,
    "prerequisites": "None. Basic programming concepts helpful.",
    "outcomes": (
        "Write SQL queries: SELECT, INSERT, UPDATE, DELETE. "
        "Filter, sort, and aggregate data with WHERE, ORDER BY, GROUP BY. "
        "Join tables with INNER, LEFT, RIGHT, FULL joins. "
        "Create tables with constraints (PRIMARY KEY, FOREIGN KEY, NOT NULL). "
        "Use subqueries and CTEs."
    ),
    "resources": "Platform-authored demonstration content. SQLite or PostgreSQL required.",
    "modules": [
        ("Module 1: SQL Basics", "SELECT, filtering, sorting, aggregation.", 0, 20.0, [
            ("1.1 Querying Data", "SELECT, WHERE, ORDER BY, LIMIT.", 0, 20),
            ("1.2 Aggregation", "COUNT, SUM, AVG, GROUP BY, HAVING.", 1, 20),
        ]),
        ("Module 2: Joins and Subqueries", "Combining data from multiple tables.", 1, 20.0, [
            ("2.1 Joins", "INNER, LEFT, RIGHT, FULL OUTER joins.", 0, 20),
            ("2.2 Subqueries and CTEs", "Nested queries, WITH clause.", 1, 20),
        ]),
    ],
})

COURSES.append({
    "code": "PRG602",
    "title": "Database Design, Transactions & Query Optimization",
    "level": "intermediate",
    "hours": 50.0,
    "prerequisites": "SQL & Relational Database Fundamentals (PRG601).",
    "outcomes": (
        "Design normalized database schemas (1NF, 2NF, 3NF). "
        "Create indexes for query performance. "
        "Use transactions with ACID properties. "
        "Analyze query execution plans. "
        "Implement database constraints and triggers."
    ),
    "resources": "Platform-authored demonstration content. PostgreSQL recommended.",
    "modules": [
        ("Module 1: Schema Design and Normalization", "ER diagrams, normal forms, constraints.", 0, 25.0, [
            ("1.1 Entity-Relationship Modeling", "Entities, relationships, cardinality.", 0, 25),
            ("1.2 Normalization", "1NF, 2NF, 3NF, denormalization tradeoffs.", 1, 25),
        ]),
        ("Module 2: Transactions and Performance", "ACID, indexing, query plans.", 1, 25.0, [
            ("2.1 Transactions", "BEGIN, COMMIT, ROLLBACK, isolation levels.", 0, 25),
            ("2.2 Query Optimization", "Indexes, EXPLAIN, slow query identification.", 1, 25),
        ]),
    ],
})

# ===========================================================================
# PATH 7 — Mobile & Desktop Development
# ===========================================================================

COURSES.append({
    "code": "PRG701",
    "title": "Cross-Platform Mobile Development with Flutter",
    "level": "intermediate",
    "hours": 60.0,
    "prerequisites": "TypeScript & Modern Frontend Engineering (PRG403) or equivalent programming experience.",
    "outcomes": (
        "Build Flutter applications with Material and Cupertino widgets. "
        "Manage state with setState, Provider, or Riverpod. "
        "Handle navigation and routing. "
        "Access device features (camera, storage, sensors). "
        "Build and deploy to iOS and Android emulators."
    ),
    "resources": "Platform-authored demonstration content. Flutter SDK required.",
    "modules": [
        ("Module 1: Flutter Fundamentals", "Widgets, state, layout.", 0, 30.0, [
            ("1.1 Widgets and Layout", "Stateless/stateful widgets, Row, Column, Stack.", 0, 30),
            ("1.2 State Management", "setState, lifting state, inherited widgets.", 1, 30),
        ]),
        ("Module 2: Navigation and Device Features", "Routes, plugins, platform channels.", 1, 30.0, [
            ("2.1 Navigation", "Navigator, named routes, deep linking.", 0, 30),
            ("2.2 Device Plugins", "camera, shared_preferences, location.", 1, 30),
        ]),
    ],
})

COURSES.append({
    "code": "PRG702",
    "title": "Desktop Application Development",
    "level": "intermediate",
    "hours": 50.0,
    "prerequisites": "Python for General Software Development (PRG201) or JavaScript for Web Development (PRG402).",
    "outcomes": (
        "Build desktop applications with a GUI framework. "
        "Create menus, dialogs, and file pickers. "
        "Manage application state and settings. "
        "Package and distribute desktop applications. "
        "Handle auto-updates and code signing."
    ),
    "resources": "Platform-authored demonstration content. Examples in Electron (JavaScript) or Tkinter/PyQt (Python).",
    "modules": [
        ("Module 1: Desktop GUI Fundamentals", "Windows, controls, event handling.", 0, 25.0, [
            ("1.1 Window and Controls", "Creating windows, buttons, inputs, menus.", 0, 25),
            ("1.2 Event-Driven Programming", "Event loop, callbacks, signals.", 1, 25),
        ]),
        ("Module 2: Packaging and Distribution", "Installers, auto-update, code signing.", 1, 25.0, [
            ("2.1 Packaging", "Creating installers for Windows, macOS, Linux.", 0, 25),
            ("2.2 Distribution", "Auto-update, code signing, notarization.", 1, 25),
        ]),
    ],
})

# ===========================================================================
# PATH 8 — Software Engineering & Architecture
# ===========================================================================

COURSES.append({
    "code": "PRG801",
    "title": "Software Engineering: Requirements, Design & Modeling",
    "level": "intermediate",
    "hours": 50.0,
    "prerequisites": "Object-Oriented Programming with C++ (PRG103) or Python for General Software Development (PRG201).",
    "outcomes": (
        "Gather and document software requirements. "
        "Create UML diagrams: class, sequence, use case, state. "
        "Apply design principles: SOLID, DRY, KISS, YAGNI. "
        "Estimate effort and plan iterations. "
        "Document software designs."
    ),
    "resources": "Platform-authored demonstration content. UML modeling tool (draw.io, Lucidchart, or similar) recommended.",
    "modules": [
        ("Module 1: Requirements and Analysis", "Functional/non-functional requirements, user stories.", 0, 25.0, [
            ("1.1 Requirements Engineering", "Elicitation, documentation, validation.", 0, 25),
            ("1.2 User Stories and Use Cases", "Writing effective user stories.", 1, 25),
        ]),
        ("Module 2: Modeling and Design Principles", "UML, SOLID, design documentation.", 1, 25.0, [
            ("2.1 UML Diagrams", "Class, sequence, use case, activity diagrams.", 0, 25),
            ("2.2 Design Principles", "SOLID, DRY, KISS, YAGNI, separation of concerns.", 1, 25),
        ]),
    ],
})

COURSES.append({
    "code": "PRG802",
    "title": "Software Architecture, Design Patterns & Clean Code",
    "level": "advanced",
    "hours": 50.0,
    "prerequisites": "Software Engineering: Requirements, Design & Modeling (PRG801).",
    "outcomes": (
        "Apply creational, structural, and behavioral design patterns. "
        "Choose architectural styles: layered, hexagon, microservices. "
        "Write clean, readable, maintainable code. "
        "Refactor legacy code safely. "
        "Evaluate architectural tradeoffs."
    ),
    "resources": "Platform-authored demonstration content. References to classic design pattern literature.",
    "modules": [
        ("Module 1: Design Patterns", "Creational, structural, behavioral patterns.", 0, 25.0, [
            ("1.1 Creational Patterns", "Singleton, Factory, Abstract Factory, Builder.", 0, 25),
            ("1.2 Structural and Behavioral", "Adapter, Decorator, Observer, Strategy.", 1, 25),
        ]),
        ("Module 2: Architecture and Clean Code", "Architectural styles, refactoring, code quality.", 1, 25.0, [
            ("2.1 Architectural Styles", "Layered, hexagonal, microservices, monolith.", 0, 25),
            ("2.2 Clean Code and Refactoring", "Naming, functions, comments, refactoring patterns.", 1, 25),
        ]),
    ],
})

# ===========================================================================
# PATH 9 — Testing, Debugging & Code Quality
# ===========================================================================

COURSES.append({
    "code": "PRG901",
    "title": "Software Testing & Quality Assurance",
    "level": "intermediate",
    "hours": 40.0,
    "prerequisites": "Python for General Software Development (PRG201) or JavaScript for Web Development (PRG402).",
    "outcomes": (
        "Write unit tests with assertions and test runners. "
        "Apply test-driven development (TDD). "
        "Use test doubles: mocks, stubs, fakes. "
        "Measure code coverage. "
        "Write integration and end-to-end tests."
    ),
    "resources": "Platform-authored demonstration content. pytest (Python) or Jest (JavaScript) required.",
    "modules": [
        ("Module 1: Unit Testing and TDD", "Test writing, red-green-refactor cycle.", 0, 20.0, [
            ("1.1 Writing Unit Tests", "Assertions, test cases, test runners.", 0, 20),
            ("1.2 TDD Cycle", "Red, green, refactor. Writing tests first.", 1, 20),
        ]),
        ("Module 2: Test Doubles and Coverage", "Mocks, stubs, code coverage metrics.", 1, 20.0, [
            ("2.1 Mocks and Stubs", "Isolating units under test.", 0, 20),
            ("2.2 Code Coverage", "Line, branch, function coverage thresholds.", 1, 20),
        ]),
    ],
})

COURSES.append({
    "code": "PRG902",
    "title": "Debugging, Profiling & Performance Optimization",
    "level": "advanced",
    "hours": 40.0,
    "prerequisites": "Software Testing & Quality Assurance (PRG901).",
    "outcomes": (
        "Use debuggers: breakpoints, step-through, variable inspection. "
        "Profile applications to find bottlenecks. "
        "Optimize time and space complexity. "
        "Debug concurrency issues and memory leaks. "
        "Use logging and observability tools."
    ),
    "resources": "Platform-authored demonstration content. Browser dev tools, IDE debugger, profiler recommended.",
    "modules": [
        ("Module 1: Debugging Techniques", "Breakpoints, step-through, logging.", 0, 20.0, [
            ("1.1 Interactive Debugging", "Breakpoints, watches, call stack.", 0, 20),
            ("1.2 Logging and Observability", "Log levels, structured logging, tracing.", 1, 20),
        ]),
        ("Module 2: Profiling and Optimization", "CPU/memory profiling, algorithmic optimization.", 1, 20.0, [
            ("2.1 Profiling", "CPU profilers, memory profilers, flame graphs.", 0, 20),
            ("2.2 Optimization", "Algorithmic improvements, caching, lazy loading.", 1, 20),
        ]),
    ],
})

# ===========================================================================
# PATH 10 — Git & Collaborative Development
# ===========================================================================

COURSES.append({
    "code": "PRG1001",
    "title": "Git & Version Control",
    "level": "beginner",
    "hours": 30.0,
    "prerequisites": "None.",
    "outcomes": (
        "Initialize and manage Git repositories. "
        "Commit, branch, merge, and resolve conflicts. "
        "Use remote repositories (push, pull, clone). "
        "Apply .gitignore and version control best practices. "
        "Recover from mistakes: reset, revert, reflog."
    ),
    "resources": "Platform-authored demonstration content. Git installed locally required.",
    "modules": [
        ("Module 1: Git Essentials", "init, add, commit, log, diff.", 0, 15.0, [
            ("1.1 Basic Git Workflow", "init, add, commit, status, log.", 0, 20),
            ("1.2 Viewing Changes", "diff, show, blame.", 1, 20),
        ]),
        ("Module 2: Branching and Remotes", "Branch, merge, push, pull, conflicts.", 1, 15.0, [
            ("2.1 Branching and Merging", "Branch, checkout, merge, rebase.", 0, 20),
            ("2.2 Remotes and Collaboration", "clone, push, pull, fetch, conflict resolution.", 1, 20),
        ]),
    ],
})

COURSES.append({
    "code": "PRG1002",
    "title": "Collaborative Development & CI/CD Workflows",
    "level": "intermediate",
    "hours": 40.0,
    "prerequisites": "Git & Version Control (PRG1001).",
    "outcomes": (
        "Work with pull requests and code reviews. "
        "Resolve merge conflicts in team settings. "
        "Set up CI/CD pipelines with GitHub Actions or similar. "
        "Automate testing and deployment. "
        "Manage releases and versioning."
    ),
    "resources": "Platform-authored demonstration content. GitHub or GitLab account recommended.",
    "modules": [
        ("Module 1: Team Collaboration", "Pull requests, code reviews, forking.", 0, 20.0, [
            ("1.1 Pull Request Workflow", "Fork, branch, PR, review, merge.", 0, 20),
            ("1.2 Code Review", "Review criteria, feedback, approval.", 1, 20),
        ]),
        ("Module 2: CI/CD Pipelines", "Automated testing, build, deploy.", 1, 20.0, [
            ("2.1 CI Fundamentals", "Build automation, test automation, artifacts.", 0, 20),
            ("2.2 CD and Deployment", "Deployment strategies, rollback, environment management.", 1, 20),
        ]),
    ],
})


def main() -> int:
    # Ensure tables exist on the demo database.
    models_base.Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()
    try:
        user = _ensure_demo_user(db)
        owner_id = user.id

        total_courses = 0
        total_modules = 0
        total_topics = 0
        total_lessons = 0

        for course_data in COURSES:
            course = _ensure_course(
                db,
                owner_id,
                course_code=course_data["code"],
                title=course_data["title"],
                subject_domain="programming",
                difficulty_level=course_data["level"],
                estimated_hours=course_data["hours"],
                prerequisites=course_data["prerequisites"],
                learning_outcomes=course_data["outcomes"],
                resources=course_data["resources"],
            )
            total_courses += 1

            for mod_idx, (mod_title, mod_desc, mod_order, mod_hours, topics) in enumerate(
                course_data["modules"]
            ):
                module = _ensure_module(
                    db,
                    course_id=course.id,
                    owner_id=owner_id,
                    title=mod_title,
                    description=mod_desc,
                    order_index=mod_order,
                    estimated_hours=mod_hours,
                )
                total_modules += 1

                for top_idx, topic_data in enumerate(topics):
                    # Handle both structures:
                    #   (title, desc, order, [lessons...])  → proper topic with lessons
                    #   (title, content, order, minutes)     → direct lesson (wrap in topic)
                    if isinstance(topic_data[3], list):
                        top_title, top_desc, top_order, lessons = topic_data
                        topic = _ensure_topic(
                            db,
                            course_id=course.id,
                            owner_id=owner_id,
                            module_id=module.id,
                            title=top_title,
                            description=top_desc,
                            order_index=top_order,
                        )
                        total_topics += 1
                    else:
                        # Direct lesson — create a synthetic topic for it
                        les_title, les_content, les_order, les_minutes = topic_data
                        topic = _ensure_topic(
                            db,
                            course_id=course.id,
                            owner_id=owner_id,
                            module_id=module.id,
                            title=les_title,
                            description=les_content[:100] + "...",
                            order_index=les_order,
                        )
                        total_topics += 1
                        lessons = [(les_title, les_content, les_order, les_minutes)]

                    for les_idx, (les_title, les_content, les_order, les_minutes) in enumerate(
                        lessons
                    ):
                        _ensure_lesson(
                            db,
                            topic_id=topic.id,
                            owner_id=owner_id,
                            title=les_title,
                            content=les_content,
                            order_index=les_order,
                            estimated_minutes=les_minutes,
                        )
                        total_lessons += 1

        db.commit()
        print("Programming courses seeded successfully.")
        print(f"  user_id={user.id} email={DEMO_USER_EMAIL}")
        print(f"  courses={total_courses}")
        print(f"  modules={total_modules}")
        print(f"  topics={total_topics}")
        print(f"  lessons={total_lessons}")
        print(f"  All courses subject_domain='programming', is_published=True")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
