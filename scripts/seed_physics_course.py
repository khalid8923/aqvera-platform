#!/usr/bin/env python3
"""Seed a Physics course with real educational content."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Force the database URL to point to the backend's database
os.environ['DATABASE_URL'] = 'sqlite:///D:/AQVERA/backend/aqvera.db'

from sqlalchemy.orm import Session
from app.core.deps import get_db_session
from app.models.course import Course, User, Module, Lesson
from app.models.study import Topic
from app.services import course as course_service
from app.core.security import get_password_hash


def create_lesson_1_1(topics_m1):
    """Vectors: Magnitude, Direction, and Components"""
    return Lesson(
        topic_id=topics_m1[0].id,
        title="Vectors: Magnitude, Direction, and Components",
        content="""# Vectors: Magnitude, Direction, and Components

A **vector** is a quantity that has both magnitude and direction. Unlike scalars (which have only magnitude), vectors are essential for describing physical quantities like displacement, velocity, and force.

## Vector Representation

Vectors can be represented in several ways:

1. **Graphical**: An arrow where length represents magnitude and direction represents... direction.
2. **Component form**: $\\vec{A} = A_x \\hat{i} + A_y \\hat{j} + A_z \\hat{k}$
3. **Magnitude-direction**: $A$ at angle $\\theta$ from the x-axis

## Vector Operations

### Addition
Vector addition follows the parallelogram law or tip-to-tail method:
$$\\vec{C} = \\vec{A} + \\vec{B}$$
In components: $C_x = A_x + B_x$, $C_y = A_y + B_y$.

### Scalar Multiplication
Multiplying a vector by a scalar $k$:
$$k\\vec{A} = kA_x \\hat{i} + kA_y \\hat{j} + kA_z \\hat{k}$$
If $k > 0$, direction unchanged; if $k < 0$, direction reversed.

## Unit Vectors

A unit vector has magnitude 1. In Cartesian coordinates:
$$\\hat{i} = (1, 0, 0), \\quad \\hat{j} = (0, 1, 0), \\quad \\hat{k} = (0, 0, 1)$$
Any vector can be expressed as:
$$\\vec{A} = A_x \\hat{i} + A_y \\hat{j} + A_z \\hat{k}$$
where $A_x = A \\cos \\theta_x$, etc.

## Worked Example

> **Example 1.1**: A hiker walks 3 km east, then 4 km north. Find the resultant displacement.

**Solution**:
Let $\\vec{d_1} = 3\\hat{i}$ km and $\\vec{d_2} = 4\\hat{j}$ km.
$$\\vec{R} = \\vec{d_1} + \\vec{d_2} = 3\\hat{i} + 4\\hat{j} \\text{ km}$$
Magnitude: $R = \\sqrt{3^2 + 4^2} = 5$ km
Direction: $\\theta = \\tan^{-1}(4/3) \\approx 53.1^\\circ$ north of east

## Key Takeaways

- Vectors have magnitude and direction; scalars have only magnitude
- Vector addition is commutative and associative
- Components make vector calculations systematic
- Unit vectors provide a basis for expressing any vector""",
        content_type="markdown",
        order_index=0,
        estimated_minutes=20,
        is_published=True,
    )


def create_lesson_1_2(topics_m1):
    """Vector Dot Product and Cross Product"""
    return Lesson(
        topic_id=topics_m1[0].id,
        title="Vector Dot Product and Cross Product",
        content="""# Vector Dot Product and Cross Product

Two essential vector operations for physics are the dot product and cross product.

## Dot Product (Scalar Product)

The dot product of two vectors $\\vec{A}$ and $\\vec{B}$:
$$\\vec{A} \\cdot \\vec{B} = |A||B|\\cos\\theta = A_xB_x + A_yB_y + A_zB_z$$
where $\\theta$ is the angle between the vectors.

**Properties**:
- Commutative: $\\vec{A} \\cdot \\vec{B} = \\vec{B} \\cdot \\vec{A}$
- Distributive: $\\vec{A} \\cdot (\\vec{B} + \\vec{C}) = \\vec{A} \\cdot \\vec{B} + \\vec{A} \\cdot \\vec{C}$
- $\\vec{A} \\cdot \\vec{A} = |A|^2$
- Perpendicular vectors: $\\vec{A} \\cdot \\vec{B} = 0$

## Cross Product (Vector Product)

The cross product produces a vector perpendicular to both input vectors:
$$\\vec{A} \\times \\vec{B} = |A||B|\\sin\\theta \\, \\hat{n}$$
where $\\hat{n}$ is a unit vector perpendicular to the plane of $\\vec{A}$ and $\\vec{B}$, determined by the right-hand rule.

In components:
$$\\vec{A} \\times \\vec{B} = \\begin{vmatrix} \\hat{i} & \\hat{j} & \\hat{k} \\\\ A_x & A_y & A_z \\\\ B_x & B_y & B_z \\end{vmatrix}$$

**Properties**:
- Anticommutative: $\\vec{A} \\times \\vec{B} = -\\vec{B} \\times \\vec{A}$
- Distributive: $\\vec{A} \\times (\\vec{B} + \\vec{C}) = \\vec{A} \\times \\vec{B} + \\vec{A} \\times \\vec{C}$
- $\\vec{A} \\times \\vec{A} = \\vec{0}$
- Parallel vectors: $\\vec{A} \\times \\vec{B} = \\vec{0}$

## Worked Example

> **Example 1.2**: Find the angle between $\\vec{A} = 2\\hat{i} + 3\\hat{j} - \\hat{k}$ and $\\vec{B} = -\\hat{i} + 2\\hat{j} + 4\\hat{k}$.

**Solution**:
Dot product: $\\vec{A} \\cdot \\vec{B} = (2)(-1) + (3)(2) + (-1)(4) = -2 + 6 - 4 = 0$
Since $\\vec{A} \\cdot \\vec{B} = 0$, the vectors are perpendicular: $\\theta = 90^\\circ$.

## Key Takeaways

- Dot product yields a scalar; cross product yields a vector
- Dot product relates to angle cosine; cross product relates to angle sine
- Right-hand rule determines cross product direction
- Dot product: work, projections; Cross product: torque, angular momentum""",
        content_type="markdown",
        order_index=1,
        estimated_minutes=25,
        is_published=True,
    )


def create_lesson_1_3(topics_m1):
    """Position, Displacement, and Average Velocity"""
    return Lesson(
        topic_id=topics_m1[1].id,
        title="Position, Displacement, and Average Velocity",
        content="""# Position, Displacement, and Average Velocity

Kinematics is the study of motion without considering its causes. We begin by defining the fundamental quantities.

## Position and Displacement

**Position** $\\vec{r}$ is a vector from the origin of a coordinate system to the particle's location.

**Displacement** $\\Delta\\vec{r}$ is the change in position:
$$\\Delta\\vec{r} = \\vec{r}_f - \\vec{r}_i$$
Displacement is a vector; it points from initial to final position.

## Average Velocity

Average velocity is displacement divided by time interval:
$$\\vec{v}_{avg} = \\frac{\\Delta\\vec{r}}{\\Delta t} = \\frac{\\vec{r}_f - \\vec{r}_i}{t_f - t_i}$$
Average velocity is a vector in the same direction as displacement.

## Average Speed

Average speed is a scalar:
$$v_{avg} = \\frac{\\text{total distance traveled}}{\\Delta t}$$
Note: Speed $\\ge$ magnitude of velocity (equality only for straight-line motion).

## Worked Example

> **Example 1.3**: A car travels 100 km east in 2 hours, then 50 km west in 1 hour. Find average velocity and average speed.

**Solution**:
Displacement: $\\Delta x = 100 - 50 = 50$ km east
Total time: $\\Delta t = 3$ h
$$v_{avg} = \\frac{50 \\text{ km}}{3 \\text{ h}} \\approx 16.7 \\text{ km/h east}$$
Total distance: $100 + 50 = 150$ km
$$v_{avg} = \\frac{150 \\text{ km}}{3 \\text{ h}} = 50 \\text{ km/h}$$

## Key Takeaways

- Displacement is a vector; distance is a scalar
- Average velocity = displacement/time; average speed = distance/time
- Average speed $\\ge$ |average velocity|""",
        content_type="markdown",
        order_index=0,
        estimated_minutes=20,
        is_published=True,
    )


def create_lesson_1_4(topics_m1):
    """Instantaneous Velocity and Acceleration"""
    return Lesson(
        topic_id=topics_m1[1].id,
        title="Instantaneous Velocity and Acceleration",
        content="""# Instantaneous Velocity and Acceleration

Kinematics is the study of motion without considering its causes. We begin by defining the fundamental quantities.

## Instantaneous Velocity

Instantaneous velocity is the limit of average velocity as the time interval approaches zero:
$$\\vec{v} = \\lim_{\\Delta t \\to 0} \\frac{\\Delta\\vec{r}}{\\Delta t} = \\frac{d\\vec{r}}{dt}$$
Velocity is the time derivative of position. In components:
$$v_x = \\frac{dx}{dt}, \\quad v_y = \\frac{dy}{dt}, \\quad v_z = \\frac{dz}{dt}$$

## Instantaneous Acceleration

Acceleration is the rate of change of velocity:
$$\\vec{a} = \\lim_{\\Delta t \\to 0} \\frac{\\Delta\\vec{v}}{\\Delta t} = \\frac{d\\vec{v}}{dt} = \\frac{d^2\\vec{r}}{dt^2}$$
Acceleration is the second derivative of position.

## Motion with Constant Acceleration

For constant acceleration $\\vec{a} = a\\hat{i}$ (one dimension):

$$v = v_0 + at$$
$$x = x_0 + v_0t + \\frac{1}{2}at^2$$
$$v^2 = v_0^2 + 2a(x - x_0)$$

## Worked Example

> **Example 1.4**: A particle moves along the x-axis with $x(t) = 3t^2 - 2t + 1$ (meters). Find velocity and acceleration at $t = 2$ s.

**Solution**:
$v = \\frac{dx}{dt} = 6t - 2$
At $t = 2$: $v = 6(2) - 2 = 10$ m/s
$a = \\frac{dv}{dt} = 6$ m/s\u00b2 (constant)

## Key Takeaways

- Velocity is the time derivative of position
- Acceleration is the time derivative of velocity
- For constant acceleration, three kinematic equations relate $x, v, a, t$
- Derivatives provide instantaneous rates of change""",
        content_type="markdown",
        order_index=1,
        estimated_minutes=25,
        is_published=True,
    )


def create_lesson_1_5(topics_m1):
    """Free Fall and Projectile Motion"""
    return Lesson(
        topic_id=topics_m1[1].id,
        title="Free Fall and Projectile Motion",
        content="""# Free Fall and Projectile Motion

Near Earth's surface, gravity provides a constant downward acceleration $g \\approx 9.8$ m/s\u00b2.

## Free Fall

An object in free fall (no air resistance) experiences constant acceleration:
$$a_y = -g = -9.8 \\text{ m/s}^2$$
Using kinematic equations with $a_y = -g$:
$$v_y = v_{y0} - gt$$
$$y = y_0 + v_{y0}t - \\frac{1}{2}gt^2$$
$$v_y^2 = v_{y0}^2 - 2g(y - y_0)$$

## Projectile Motion

A projectile moves under gravity alone after launch. The horizontal and vertical motions are independent:

Horizontal ($x$): $a_x = 0$, $v_x = v_{x0} = v_0\\cos\\theta_0$
Vertical ($y$): $a_y = -g$ with kinematic equations

## Key Equations

Time of flight: $T = \\frac{2v_0\\sin\\theta_0}{g}$
Maximum height: $H = \\frac{v_0^2\\sin^2\\theta_0}{2g}$
Range: $R = \\frac{v_0^2\\sin(2\\theta_0)}{g}$

## Worked Example

> **Example 1.5**: A projectile is launched at 30 m/s at 45\u00b0 above horizontal. Find maximum height and range.

**Solution**:
$v_{0y} = 30\\sin 45^\\circ = 21.2$ m/s
$H = \\frac{(21.2)^2}{2(9.8)} = 22.9$ m
$R = \\frac{30^2\\sin 90^\\circ}{9.8} = 91.8$ m

## Key Takeaways

- Free fall: constant acceleration $g$ downward
- Projectile motion: independent x and y components
- Maximum range at 45\u00b0 launch angle (no air resistance)
- Time of flight depends only on vertical component""",
        content_type="markdown",
        order_index=2,
        estimated_minutes=30,
        is_published=True,
    )


def create_lesson_1_6(topics_m1):
    """Relative Velocity and Reference Frames"""
    return Lesson(
        topic_id=topics_m1[2].id,
        title="Relative Velocity and Reference Frames",
        content="""# Relative Velocity and Reference Frames

Velocity is always measured relative to a reference frame. Different observers in different frames measure different velocities for the same object.

## Galilean Velocity Addition

If an object moves with velocity $\\vec{v}_{PA}$ relative to frame A, and frame A moves with velocity $\\vec{v}_{AB}$ relative to frame B, then the object's velocity relative to B is:
$$\\vec{v}_{PB} = \\vec{v}_{PA} + \\vec{v}_{AB}$$
This is the **Galilean velocity addition** formula.

## Worked Example

> **Example 1.6**: A boat crosses a river with velocity 4 m/s relative to the water. The river flows at 3 m/s. Find the boat's velocity relative to the ground.

**Solution**:
Let water frame = A, ground frame = B.
$\\vec{v}_{PA} = 4\\hat{j}$ m/s (across river)
$\\vec{v}_{AB} = 3\\hat{i}$ m/s (river flow)
$\\vec{v}_{PB} = 3\\hat{i} + 4\\hat{j}$ m/s
Speed: $v = \\sqrt{3^2 + 4^2} = 5$ m/s
Direction: $\\theta = \\tan^{-1}(4/3) \\approx 53.1^\\circ$ from downstream

## Key Takeaways

- Velocity is frame-dependent
- Velocities add vectorially between frames
- The Galilean transformation works for speeds $\\ll c$ (speed of light)""",
        content_type="markdown",
        order_index=0,
        estimated_minutes=20,
        is_published=True,
    )


def seed_physics_course(db: Session):
    """Create a complete Physics 101 course with modules, topics, and lessons."""

    # Get or create a demo user (owner)
    demo_user = db.query(User).filter(User.email == "demo@aqvera.edu").first()
    if not demo_user:
        demo_user = User(
            email="demo@aqvera.edu",
            password_hash=get_password_hash("demo123"),
            full_name="Physics Instructor",
            is_active=True,
            email_verified=True,
        )
        db.add(demo_user)
        db.commit()
        db.refresh(demo_user)

    # Create the course
    course = Course(
        title="Physics 101: Mechanics and Motion",
        course_code="PHYS 101",
        university="AQVERA University",
        department="Physics",
        semester="Fall 2026",
        description=(
            "An introductory calculus-based physics course covering classical mechanics. "
            "Students will learn the fundamental principles of motion, forces, energy, and momentum, "
            "and apply them to solve real-world physics problems. This course emphasizes conceptual "
            "understanding alongside mathematical rigor."
        ),
        primary_language="en",
        subject_domain="physics",
        difficulty_level="beginner",
        estimated_hours=45.0,
        prerequisites="Calculus I (differentiation and integration). High school physics recommended but not required.",
        learning_outcomes=(
            "1. Apply vector algebra to describe motion in two and three dimensions.\n"
            "2. Analyze forces using Newton's laws and free-body diagrams.\n"
            "3. Solve problems involving work, kinetic energy, and potential energy.\n"
            "4. Apply conservation of momentum to collisions and explosions.\n"
            "5. Analyze rotational motion using torque and angular momentum.\n"
            "6. Solve problems involving simple harmonic motion and waves."
        ),
        teaching_format="self_paced",
        resources=(
            "Primary: Halliday, Resnick & Walker - Fundamentals of Physics (12th ed.)\n"
            "Supplementary: MIT OpenCourseWare 8.01 Classical Mechanics\n"
            "Video: Khan Academy Physics playlist\n"
            "Practice: Physics Classroom interactive simulations"
        ),
        is_published=True,
        owner_id=demo_user.id,
    )
    db.add(course)
    db.commit()
    db.refresh(course)

    print(f"Created course: {course.title} (ID: {course.id})")

    # Module 1: Kinematics
    module1 = Module(
        course_id=course.id,
        title="Module 1: Kinematics - Describing Motion",
        description="Learn to describe motion mathematically using vectors, position, velocity, and acceleration.",
        order_index=0,
        estimated_hours=8.0,
    )
    db.add(module1)
    db.commit()
    db.refresh(module1)

    # Topics for Module 1
    topics_m1 = [
        Topic(
            course_id=course.id,
            module_id=module1.id,
            title="1.1 Vectors and Coordinate Systems",
            description="Vector algebra, components, and coordinate systems for describing position.",
            order_index=0,
        ),
        Topic(
            course_id=course.id,
            module_id=module1.id,
            title="1.2 One-Dimensional Kinematics",
            description="Position, displacement, velocity, and acceleration in one dimension.",
            order_index=1,
        ),
        Topic(
            course_id=course.id,
            module_id=module1.id,
            title="1.3 Two- and Three-Dimensional Kinematics",
            description="Projectile motion, circular motion, and relative velocity.",
            order_index=2,
        ),
    ]
    for t in topics_m1:
        db.add(t)
    db.commit()
    for t in topics_m1:
        db.refresh(t)

    # Create lessons using factory functions
    lessons = [
        create_lesson_1_1(topics_m1),
        create_lesson_1_2(topics_m1),
        create_lesson_1_3(topics_m1),
        create_lesson_1_4(topics_m1),
        create_lesson_1_5(topics_m1),
        create_lesson_1_6(topics_m1),
    ]

    for lesson in lessons:
        db.add(lesson)
    db.commit()

    print("Created Physics 101 course with Module 1 (Kinematics)")
    print("  - 3 topics, 6 lessons")
    print("  - Total estimated time: ~140 minutes")
    print()
    print("Course is ready for learning!")
    print(f"Course URL: /courses/{course.id}")
    print(f"First lesson URL: /courses/{course.id}/lessons/{lessons[0].id}")


if __name__ == "__main__":
    db = next(get_db_session())
    try:
        seed_physics_course(db)
    finally:
        db.close()