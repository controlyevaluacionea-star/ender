import reflex as rx

def profile_view() -> rx.Component:
    return rx.center(
        rx.vstack(
            rx.heading("Página de Perfil", size="7"),
            rx.text("Aquí se mostrará la información del perfil del usuario."),
            class_name="p-8 bg-white rounded-lg shadow-lg",
        ),
        class_name="min-h-screen bg-gray-50 flex items-center justify-center"
    )
