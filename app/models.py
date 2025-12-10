import reflex as rx
import datetime


class Subject(rx.Model, table=True):
    """Representa una asignatura impartida por un docente."""
    name: str
    teacher_id: int = rx.Field(foreign_key="user.id")
    teacher: "User" = rx.Field(back_populates="subjects")
    activities: list["Activity"] = rx.Field(back_populates="subject")


class Activity(rx.Model, table=True):
    """Representa una actividad calificada dentro de una asignatura."""
    name: str
    description: str | None
    activity_date: datetime.date = rx.Field(default_factory=datetime.date.today)
    subject_id: int = rx.Field(foreign_key="subject.id")
    subject: Subject = rx.Field(back_populates="activities")
    grades: list["Grade"] = rx.Field(back_populates="activity")


class Grade(rx.Model, table=True):
    """Representa la calificación de un estudiante en una actividad."""
    score: float
    student_id: int = rx.Field(foreign_key="student.id")
    activity_id: int = rx.Field(foreign_key="activity.id")
    student: "Student" = rx.Field(back_populates="grades")
    activity: Activity = rx.Field(back_populates="grades")


# Es necesario añadir las relaciones inversas a los modelos User y Student.
# Asumo que estos modelos existen en algún lugar como `app.models` o `rx.Model`.
# Si no es así, necesitaríamos definirlos.
#
# En el modelo User (docente):
# subjects: list["Subject"] = rx.Field(back_populates="teacher")
#
# En el modelo Student:
# grades: list["Grade"] = rx.Field(back_populates="student")