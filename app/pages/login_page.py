import reflex as rx
from app.states.auth_state import AuthState


def login_page() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.el.div(
                    rx.el.img(
                        src="/aniversario.png",
                        alt="Logo Aniversario",
                        class_name="w-[500px] h-auto",
                    ),
                    class_name="text-center",
                ),
                class_name="hidden lg:flex flex-col justify-center items-center p-12 w-1/2 bg-teal-900 overflow-hidden",
                #background_image="radial-gradient(circle, hsl(0, 0%, 39%) 1px, transparent 1px)",
                #mask="radial-gradient(50% 100% at 50% 50%, hsl(0, 0%, 0%, 1), hsl(0, 0%, 0%, 0))",
            ),
            rx.el.div(
                rx.el.div(
                    rx.el.div(
                        rx.el.img(
                            src="/logo.png",
                            alt="Logo",
                            class_name="mx-auto h-32 w-auto mb-6",
                        ),
                        rx.el.h2(
                            "Bienvenido de vuelta",
                            class_name="text-3xl font-bold text-gray-900 mb-2",
                        ),
                        rx.el.p(
                            "Por favor, introduce tus datos para iniciar sesión.",
                            class_name="text-gray-500 mb-8",
                        ),
                        rx.cond(
                            AuthState.error_message != "",
                            rx.el.div(
                                rx.icon(
                                    "badge_alert",
                                    class_name="h-5 w-5 text-red-500 mr-2",
                                ),
                                rx.el.span(
                                    AuthState.error_message,
                                    class_name="text-sm text-red-600 font-medium",
                                ),
                                class_name="bg-red-50 border border-red-100 rounded-lg p-4 flex items-center mb-6 animate-fade-in",
                            ),
                        ),
                        rx.el.form(
                            rx.el.div(
                                rx.el.label(
                                    "Correo Electrónico",
                                    class_name="block text-sm font-semibold text-gray-700 mb-2",
                                ),
                                rx.el.input(
                                    type="email",
                                    name="email",
                                    placeholder="Correo Electrónico",
                                    required=True,
                                    class_name="w-full px-4 py-3 rounded-xl bg-gray-50 border border-gray-200 focus:border-teal-500 focus:ring-2 focus:ring-teal-200 outline-none transition-all text-gray-900 placeholder-gray-400",
                                ),
                                class_name="mb-5",
                            ),
                            rx.el.div(
                                rx.el.label(
                                    "Contraseña",
                                    class_name="block text-sm font-semibold text-gray-700 mb-2",
                                ),
                                rx.el.input(
                                    type="password",
                                    name="password",
                                    placeholder="••••••••",
                                    required=True,
                                    class_name="w-full px-4 py-3 rounded-xl bg-gray-50 border border-gray-200 focus:border-teal-500 focus:ring-2 focus:ring-teal-200 outline-none transition-all text-gray-900 placeholder-gray-400",
                                ),
                                class_name="mb-8",
                            ),
                            rx.el.button(
                                rx.cond(
                                    AuthState.is_loading,
                                    rx.el.div(
                                        rx.spinner(
                                            size="2", class_name="text-white mr-2"
                                        ),
                                        "Iniciando sesión...",
                                        class_name="flex items-center justify-center",
                                    ),
                                    "Iniciar Sesión",
                                ),
                                type="submit",
                                disabled=AuthState.is_loading,
                                class_name="w-full py-3.5 rounded-xl bg-teal-600 text-white font-semibold hover:bg-teal-700 active:bg-teal-800 transition-all shadow-lg shadow-teal-200 disabled:opacity-70 disabled:cursor-not-allowed",
                            ),
                            on_submit=AuthState.login,
                        ),
                        rx.el.div(
                            rx.el.span("¿No tienes una cuenta? ", class_name="text-gray-500"),
                            rx.el.a(
                                "Crear una cuenta",
                                href="/register",
                                class_name="text-teal-600 font-semibold hover:text-teal-700 hover:underline transition-colors",
                            ),
                            class_name="mt-8 text-center text-sm",
                        ),
                    ),
                    class_name="w-full max-w-md",
                ),
                class_name="w-full lg:w-1/2 flex items-center justify-center p-8 bg-white",
            ),
            class_name="flex min-h-screen w-full bg-white",
        ),
        class_name="font-['Helvetica',_sans-serif]",
    )