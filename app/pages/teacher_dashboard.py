import reflex as rx
from app.states.main_state import MainState
from app.components.sidebar import sidebar
from app.components.student_loader import student_loader
from app.components.shared import dashboard_loading, header
from app.components.profile import profile_view


def gradebook_view() -> rx.Component:
    return rx.box(
        rx.heading("Registro de Evaluación", class_name="text-2xl font-bold text-gray-900 mb-6"), 
        student_loader(),
        class_name="animate-fade-in max-w-6xl mx-auto w-full",
    )


def teacher_dashboard() -> rx.Component:
    """The main dashboard page for teachers."""
    return rx.box(
        rx.cond(
            MainState.is_loading,
            dashboard_loading(),
            rx.box(
                sidebar(),
                rx.box(
                    header(),
                    rx.box(
                        rx.match(
                            MainState.current_view,
                            ("gradebook", gradebook_view()),
                            ("profile", profile_view()),
                            gradebook_view(),
                        ),
                        as_="main", class_name="flex-1 p-4 md:p-8 overflow-y-auto"
                    ),
                    class_name=MainState.main_content_class,
                ),
                class_name="flex h-screen w-full overflow-hidden",
            ),
        ),
        class_name="font-['Open_Sans']",
    )