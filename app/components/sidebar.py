import reflex as rx
from app.states.auth_state import AuthState
from app.states.main_state import MainState

def sidebar_item(text: str, icon: str, view_name: str, color_class: str = "orange") -> rx.Component:
    """
    A navigation item in the sidebar.
    """
    active = MainState.current_view == view_name
    
    # Define colors based on the role theme passed
    active_bg = f"bg-{color_class}-50"
    active_text = f"text-{color_class}-700"
    icon_active = f"text-{color_class}-600"
    
    # CORRECCIÓN 1: Usamos f-string para concatenar las clases condicionales de forma segura
    return rx.tooltip(
        rx.el.button(
            rx.icon(
                icon,
                class_name=rx.cond(
                    active, 
                    f"{icon_active} transition-colors", 
                    "text-gray-500 group-hover:text-gray-700 transition-colors"
                ),
                size=22, 
            ),
            rx.cond(
                ~MainState.sidebar_collapsed,
                rx.el.span(
                    text,
                    class_name="font-medium text-sm whitespace-nowrap overflow-hidden transition-all duration-200 fade-in",
                ),
            ),
            on_click=lambda: MainState.set_view(view_name),
            # Usamos f-string para combinar las dos condiciones en una sola cadena reactiva
            class_name=f"""
                {rx.cond(
                    active,
                    f"flex items-center {active_bg} {active_text} border-r-4 border-{color_class}-600",
                    "flex items-center text-gray-600 hover:bg-gray-50 hover:text-gray-900 group"
                )} 
                {rx.cond(
                    MainState.sidebar_collapsed,
                    "w-full justify-center py-3 px-0 rounded-none", 
                    "w-full gap-3 px-4 py-3 rounded-r-full mr-2"
                )}
            """,
        ),
        content=text,
        side="right",
        delay_duration=0,
    )

def sidebar() -> rx.Component:
    """The responsive sidebar component with collapsible state."""
    
    # Menu Items
    teacher_menu = [
        sidebar_item("Registro de Evaluación", "clipboard-list", "gradebook", "orange"),
        sidebar_item("Perfil", "user", "profile", "orange"),
    ]
    coordinator_menu = [
        sidebar_item("Visión General", "layout-dashboard", "coordinator_overview", "indigo"),
        sidebar_item("Perfil", "user", "profile", "indigo"),
    ]
    maestra_menu = [
        sidebar_item("Registro de Notas", "clipboard-list", "maestra_gradebook", "pink"),
        sidebar_item("Perfil", "user", "profile", "pink"),
    ]

    # Clases comunes para el icono
    icon_common_classes = "flex-shrink-0 transition-transform hover:scale-110 cursor-pointer"

    return rx.el.aside(
        # Mobile Overlay
        rx.cond(
            MainState.mobile_sidebar_open,
            rx.el.div(
                class_name="fixed inset-0 bg-gray-900/50 z-40 backdrop-blur-sm lg:hidden transition-opacity",
                on_click=MainState.toggle_mobile_sidebar,
            ),
        ),
        # Sidebar Container
        rx.el.div(
            rx.el.div(
                # LOGO AREA
                rx.el.div(
                    rx.icon(
                        "graduation-cap",
                        # CORRECCIÓN 2: Incluir las clases estáticas DENTRO del match para evitar sumar Var + String
                        class_name=rx.match(
                            AuthState.user_role,
                            ("coordinator", f"h-8 w-8 text-indigo-600 {icon_common_classes}"),
                            ("maestra", f"h-8 w-8 text-pink-600 {icon_common_classes}"),
                            f"h-8 w-8 text-orange-600 {icon_common_classes}"
                        ),
                        on_click=MainState.toggle_sidebar_collapse,
                    ),
                    # Title only visible when expanded
                    rx.cond(
                        ~MainState.sidebar_collapsed,
                        rx.el.div(
                            rx.el.span(
                                rx.match(
                                    AuthState.user_role,
                                    ("coordinator", "Portal Coordinación"),
                                    ("maestra", "Portal Maestra"),
                                    "Portal Docente"
                                ),
                                class_name="text-lg font-bold text-gray-900 tracking-tight leading-none",
                            ),
                            rx.el.span(
                                "Panel de Control",
                                class_name="text-xs text-gray-500 font-medium uppercase tracking-wider",
                            ),
                            class_name="flex flex-col ml-3 fade-in overflow-hidden whitespace-nowrap",
                        ),
                    ),
                    class_name=rx.cond(
                        MainState.sidebar_collapsed,
                        "flex items-center justify-center w-full",
                        "flex items-center w-full px-2"
                    )
                ),
                class_name="h-16 flex items-center border-b border-gray-200 bg-white"
            ),
            
            # NAVIGATION AREA
            rx.el.nav(
                rx.el.div(
                    rx.cond(
                        ~MainState.sidebar_collapsed,
                        rx.el.p(
                            "MENU PRINCIPAL",
                            class_name="px-4 text-[10px] font-bold text-gray-400 uppercase tracking-widest mb-2 mt-4",
                        ),
                        rx.el.div(class_name="h-4") # Spacer when collapsed
                    ),
                    # Render Menu based on Role
                    rx.match(
                        AuthState.user_role,
                        ("teacher", rx.fragment(*teacher_menu)),
                        ("coordinator", rx.fragment(*coordinator_menu)),
                        ("maestra", rx.fragment(*maestra_menu)),
                        rx.fragment(*teacher_menu),
                    ),
                    class_name="flex flex-col gap-1 pr-0",
                ),
                class_name="flex-1 py-2 overflow-y-auto overflow-x-hidden scrollbar-thin",
            ),
            
            # Dynamic Width & Transition Classes
            # Usamos f-string aquí también por seguridad
            class_name=f"""
                {rx.cond(MainState.sidebar_collapsed, "w-20", "w-64")} 
                bg-white border-r border-gray-200 flex flex-col transition-all duration-300 ease-in-out h-full shadow-lg lg:shadow-none absolute lg:relative z-50
            """,
            style=rx.cond(
                MainState.mobile_sidebar_open,
                {"transform": "translateX(0)"}, 
                {"transform": "translateX(0)"}
            )
        ),
        # Mobile wrapper logic (Hidden on mobile unless open)
        class_name=rx.cond(
            MainState.mobile_sidebar_open,
            "fixed inset-y-0 left-0 z-50 lg:static lg:block h-full",
            "fixed inset-y-0 left-0 z-50 lg:static hidden lg:block h-full"
        ),
    )