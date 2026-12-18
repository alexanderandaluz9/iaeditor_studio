"""Dark charcoal professional theme inspired by DaVinci Resolve and CapCut Desktop."""

DARK_THEME_QSS = """
QWidget {
    background-color: #141518;
    color: #E6E8EC;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}

QMainWindow {
    background-color: #141518;
}

#Sidebar {
    background-color: #1A1C20;
    border-right: 1px solid #282B32;
}

#SidebarLogo {
    font-size: 16px;
    font-weight: 700;
    color: #F4F6F9;
    letter-spacing: 0.5px;
    padding: 4px 0px;
}

#SidebarSubtitle {
    font-size: 11px;
    color: #8A919E;
}

QPushButton#NavButton {
    background-color: transparent;
    color: #A6ACB8;
    border: none;
    border-radius: 8px;
    padding: 10px 14px;
    text-align: left;
    font-weight: 500;
}

QPushButton#NavButton:hover {
    background-color: #23262D;
    color: #F0F2F5;
}

QPushButton#NavButton[active="true"] {
    background-color: #272B35;
    color: #FFFFFF;
    border-left: 3px solid #3B82F6;
}

QFrame#Card {
    background-color: #1B1D22;
    border: 1px solid #282B32;
    border-radius: 12px;
}

QFrame#DropZone {
    background-color: #181A1F;
    border: 1.5px dashed #3A3F4B;
    border-radius: 12px;
}

QFrame#DropZone[dragOver="true"] {
    border-color: #3B82F6;
    background-color: #1D2330;
}

QLabel#PageTitle {
    font-size: 22px;
    font-weight: 700;
    color: #F4F6F9;
}

QLabel#SectionTitle {
    font-size: 14px;
    font-weight: 600;
    color: #E2E5EB;
}

QLabel#MutedText {
    color: #8A919E;
    font-size: 12px;
}

QPushButton#PrimaryButton {
    background-color: #3B82F6;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 10px 18px;
    font-weight: 600;
}

QPushButton#PrimaryButton:hover {
    background-color: #2563EB;
}

QPushButton#PrimaryButton:disabled {
    background-color: #2A3242;
    color: #6B7280;
}

QPushButton#SecondaryButton {
    background-color: #23262D;
    color: #E6E8EC;
    border: 1px solid #323640;
    border-radius: 8px;
    padding: 9px 16px;
    font-weight: 500;
}

QPushButton#SecondaryButton:hover {
    background-color: #2B2F38;
}

QPushButton#DangerButton {
    background-color: #3A1F24;
    color: #F87171;
    border: 1px solid #5C2B33;
    border-radius: 8px;
    padding: 9px 16px;
    font-weight: 600;
}

QPushButton#DangerButton:hover {
    background-color: #4C252C;
}

QLineEdit, QTextEdit, QComboBox {
    background-color: #121317;
    color: #E6E8EC;
    border: 1px solid #2D3139;
    border-radius: 8px;
    padding: 8px 10px;
}

QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
    border-color: #3B82F6;
}

QProgressBar {
    background-color: #121317;
    border: 1px solid #282B32;
    border-radius: 6px;
    height: 10px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #3B82F6;
    border-radius: 5px;
}

QListWidget {
    background-color: #16181C;
    border: 1px solid #262930;
    border-radius: 8px;
    padding: 4px;
}

QListWidget::item {
    padding: 8px 10px;
    border-radius: 6px;
}

QListWidget::item:selected {
    background-color: #252A34;
    color: #FFFFFF;
}
"""
