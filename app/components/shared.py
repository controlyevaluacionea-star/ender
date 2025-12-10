import reflex as rx
from app.states.main_state import MainState
from app.states.auth_state import AuthState

def dashboard_loading() -> rx.Component:
    """Shared loading spinner for dashboard pages."""
    return rx.box(
        rx.spinner(size="3", class_name="text-indigo-600"),
        class_name="min-h-screen w-full flex items-center justify-center bg-white",
    )

def header_profile_menu() -> rx.Component:
    """Dropdown menu with profile info and logout button for the header."""
    return rx.cond(
        MainState.teacher_data,
        rx.popover.root(
            rx.popover.trigger(
                rx.el.div(
                    rx.avatar(
                        fallback=rx.cond(
                            (MainState.teacher_data.first_name.length() > 0) & (MainState.teacher_data.last_name.length() > 0),
                            MainState.teacher_data.first_name[0] + MainState.teacher_data.last_name[0],
                            "?"
                        ),
                        size="2",
                        radius="full",
                        class_name="cursor-pointer hover:opacity-80 transition-opacity bg-indigo-100 text-indigo-700 font-bold",
                    ),
                    class_name="flex items-center gap-2 cursor-pointer"
                )
            ),
            rx.popover.content(
                rx.el.div(
                    rx.el.div(
                        rx.el.div(
                            rx.el.p(
                                f"{MainState.teacher_data.first_name} {MainState.teacher_data.last_name}",
                                class_name="font-semibold text-gray-800 text-sm",
                            ),
                            rx.el.p(
                                MainState.teacher_data.email,
                                class_name="text-xs text-gray-500 truncate max-w-[180px]",
                            ),
                            class_name="flex flex-col",
                        ),
                        class_name="flex items-center gap-3 px-3 py-2 bg-gray-50 rounded-t-lg",
                    ),
                    rx.el.div(class_name="h-px bg-gray-200 my-1"),
                    rx.el.button(
                        rx.icon("user", class_name="h-4 w-4 mr-2"),
                        "Ver Perfil",
                        on_click=lambda: MainState.set_view("profile"),
                        class_name="flex items-center w-full px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-md transition-colors",
                    ),
                    rx.el.div(class_name="h-px bg-gray-100 my-1"),
                    rx.el.button(
                        rx.icon("log-out", class_name="h-4 w-4 mr-2"),
                        "Cerrar Sesión",
                        on_click=AuthState.logout,
                        class_name="flex items-center w-full px-3 py-2 text-sm text-red-600 hover:bg-red-50 rounded-md transition-colors font-medium",
                    ),
                    class_name="flex flex-col bg-white border border-gray-200 rounded-lg shadow-xl w-60 z-50",
                ),
                side="bottom",
                align="end",
                side_offset=5,
            ),
        ),
        rx.el.div(), 
    )

def header_title() -> rx.Component:
    """Dynamic title that appears in header only when sidebar is collapsed."""
    return rx.cond(
        MainState.sidebar_collapsed | MainState.mobile_sidebar_open,
        rx.match(
            AuthState.user_role,
            ("coordinator", rx.text("Portal Coordinación", class_name="text-lg font-bold text-gray-800 ml-4 hidden lg:block")),
            ("maestra", rx.text("Portal Maestra", class_name="text-lg font-bold text-gray-800 ml-4 hidden lg:block")),
            rx.text("Portal Docente", class_name="text-lg font-bold text-gray-800 ml-4 hidden lg:block"),
        ),
        rx.spacer()
    )

def header() -> rx.Component:
    """The header component."""
    return rx.el.header(
        rx.hstack(
            rx.hstack(
                rx.button(
                    rx.icon("menu", class_name="h-5 w-5 text-gray-600"),
                    on_click=MainState.toggle_sidebar_collapse,
                    variant="ghost",
                    class_name="p-2 hover:bg-gray-100 rounded-lg hidden lg:flex items-center justify-center", 
                ),
                rx.button(
                    rx.icon("menu", class_name="h-6 w-6 text-gray-600"),
                    on_click=MainState.toggle_mobile_sidebar,
                    variant="ghost",
                    class_name="p-2 hover:bg-gray-100 rounded-lg lg:hidden flex", 
                ),
                header_title(),
                class_name="flex items-center",
            ),
            rx.spacer(),
            header_profile_menu(),
            class_name="flex items-center justify-between w-full max-w-[1920px] mx-auto", 
        ),
        class_name="h-16 bg-white border-b border-gray-200 flex items-center px-4 sticky top-0 z-40 shadow-sm",
    )