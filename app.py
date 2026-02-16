import sys
import os

import logging
import sqlite3
import pandas as pd
import webbrowser
from datetime import datetime, date
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QFrame, QLabel, QPushButton, QButtonGroup, QStackedWidget,
    QComboBox, QDoubleSpinBox, QLineEdit, QTableWidget, 
    QTableWidgetItem, QHeaderView, QScrollArea, QProgressBar,
    QDateEdit, QFileDialog, QMessageBox
)
from PyQt6.QtCore import Qt, QTimer, QSize
from PyQt6.QtGui import QColor, QFocusEvent, QIcon, QPixmap, QPainter, QPainterPath

# Standard library for PDF generation
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

APP_VERSION = "1.0.0"

# --- CATEGORY DEFINITIONS ---
EXPENSE_CATS = [
    "Electricity Bill", "Gas Bill", "Milk Bill", "Society Bill", "Rent", "Grocery",
    "Fruits & Vegetables", "Car Maintance", "Petrol", "Investment", "Miscellanious"
]
INCOME_CATS = [
    "Salary", "Pension", "Rent", "Investments Profit", "Miscellenious"
]

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base_path, relative_path)

# Use this function whenever you load an image
icon_path = resource_path("icon.jpg")
# Example: self.setWindowIcon(QIcon(icon_path)) or Image.open(icon_path)

# --- HELPER: CIRCULAR IMAGE CONVERSION ---
def get_circular_pixmap(image_path, size=85):
    """Creates a high-quality circular crop of the provided image."""
    if not os.path.exists(image_path):
        return None
    
    # Load and scale source
    src = QPixmap(image_path)
    src = src.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
    
    # Prepare transparent output
    out_img = QPixmap(size, size)
    out_img.fill(Qt.GlobalColor.transparent)
    
    painter = QPainter(out_img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    
    # Create circular path
    path = QPainterPath()
    path.addEllipse(0, 0, size, size)
    painter.setClipPath(path)
    
    # Draw image into circle
    painter.drawPixmap(0, 0, src)
    painter.end()
    
    return out_img

# --- CUSTOM WIDGETS ---
class SmartDoubleSpinBox(QDoubleSpinBox):
    def focusInEvent(self, event: QFocusEvent):
        QTimer.singleShot(0, self.handle_focus)
        super().focusInEvent(event)

    def handle_focus(self):
        if self.value() == 0.00:
            self.lineEdit().clear()
        else:
            self.selectAll()

# --- GLOBAL STYLESHEET (Arrians v1.0 Professional Dark) ---
QSS_THEME = """
    QMainWindow { background-color: #020617; }
    
    QFrame#Sidebar { 
        background-color: #0f172a; 
        border-right: 1px solid #1e293b; 
    }
    QPushButton#NavBtn {
        text-align: left; padding: 18px 24px; border: none; color: #94a3b8; 
        font-size: 14px; border-radius: 14px; margin: 6px 20px; font-weight: 600;
    }
    QPushButton#NavBtn:hover { background-color: #1e293b; color: #f8fafc; }
    QPushButton#NavBtn:checked { 
        background-color: #3b82f6; color: white; 
        border-left: 5px solid #60a5fa;
    }

    QLabel#FooterText { color: #64748b; font-size: 11px; font-weight: bold; }
    QPushButton#SocialBtn {
        background: transparent; border: none; padding: 5px;
    }
    QPushButton#SocialBtn:hover { background: #1e293b; border-radius: 5px; }

    QWidget#MainContent { background-color: #020617; }
    
    QFrame#StatCard { 
        background-color: #1e293b; border: 1px solid #334155; 
        border-radius: 20px; padding: 25px; 
    }
    QLabel#CardTitle { color: #94a3b8; font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 2px; }
    QLabel#CardValue { color: #ffffff; font-size: 36px; font-weight: 900; margin-top: 8px; }

    QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox {
        background-color: #0f172a; border: 2px solid #1e293b; color: #f1f5f9; 
        padding: 12px; border-radius: 12px; font-size: 14px;
    }
    QLineEdit:focus { border: 2px solid #3b82f6; }

    QTableWidget {
        background-color: #0f172a; border: none; color: #e2e8f0;
        gridline-color: #1e293b; border-radius: 15px; outline: none;
    }
    QHeaderView::section {
        background-color: #1e293b; color: #60a5fa; padding: 15px; font-weight: 900; border: none;
        text-transform: uppercase; font-size: 11px;
    }

    QPushButton#PrimaryAction {
        background-color: #2563eb; color: white; border-radius: 12px; 
        padding: 15px 30px; font-weight: 800; font-size: 14px; border: none;
    }
    QPushButton#PrimaryAction:hover { background-color: #3b82f6; }
    
    QPushButton#DeleteAction {
        color: #f87171; border: 1px solid #7f1d1d; background: #450a0a;
        border-radius: 8px; padding: 8px; font-weight: bold;
    }

    QProgressBar {
        border: none; background-color: #0f172a; height: 8px;
        border-radius: 4px; text-align: center;
    }
    QProgressBar::chunk { background-color: #3b82f6; border-radius: 4px; }
"""

class DBEngine:
    def __init__(self):
        # Ensure we handle the path correctly and create directory if needed
        try:
            app_data = os.environ.get('LOCALAPPDATA', os.path.expanduser('~'))
            app_data_path = os.path.join(app_data, 'ArriansExpenseManager')
            if not os.path.exists(app_data_path):
                os.makedirs(app_data_path)
            self.db_path = os.path.join(app_data_path, "arrians_expense_v1.db")
            logging.info(f"Database stored at: {self.db_path}")
        except Exception:
            # Fallback to local directory if permission issues or other errors
            self.db_path = "arrians_expense_v1.db"
            
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        self.initialize_schema()

    def initialize_schema(self):
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT, type TEXT, category TEXT, amount REAL, note TEXT, currency TEXT DEFAULT 'PKR'
        )''')
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS budgets (
            category TEXT PRIMARY KEY, monthly_limit REAL, alert_at INTEGER DEFAULT 80
        )''')
        
        all_cats = list(set(EXPENSE_CATS + INCOME_CATS))
        for cat in all_cats:
            self.cursor.execute("INSERT OR IGNORE INTO budgets (category, monthly_limit) VALUES (?, ?)", (cat, 0))
        self.conn.commit()

    def get_summary(self, start=None, end=None):
        base_where = f"WHERE date BETWEEN '{start}' AND '{end}'" if start and end else ""
        filter_inc = f"{base_where} AND type='Income'" if base_where else "WHERE type='Income'"
        filter_exp = f"{base_where} AND type='Expense'" if base_where else "WHERE type='Expense'"

        inc_res = self.cursor.execute(f"SELECT SUM(amount) FROM records {filter_inc}").fetchone()
        exp_res = self.cursor.execute(f"SELECT SUM(amount) FROM records {filter_exp}").fetchone()
        
        inc = inc_res[0] if inc_res and inc_res[0] is not None else 0
        exp = exp_res[0] if exp_res and exp_res[0] is not None else 0
        return inc, exp

class ArriansExpenseManager(QMainWindow):
    def __init__(self):
        super().__init__()
        logging.info(f"Initializing Arrians Expense Manager. ReportLab available: {HAS_REPORTLAB}")
        self.db = DBEngine()
        self.currency = "PKR"
        self.setup_window()
        self.setup_ui()
        self.refresh_all_data()

    def setup_window(self):
        self.setWindowTitle(f"Arrians Expense Management System v{APP_VERSION}")
        self.setMinimumSize(1000, 700)
        self.setStyleSheet(QSS_THEME)

        self.icon_name = "icon.jpg"
        self.base_path = os.path.dirname(os.path.abspath(__file__))
        self.icon_path = os.path.join(self.base_path, self.icon_name)

        if os.path.exists(self.icon_path):
            app_icon = QIcon(self.icon_path)
            self.setWindowIcon(app_icon)
            if sys.platform == "win32":
                import ctypes
                my_app_id = 'arrians.expensemanager.v1.0' 
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(my_app_id)

    def setup_ui(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # 1. SIDEBAR
        self.sidebar = QFrame(objectName="Sidebar")
        self.sidebar.setFixedWidth(280)
        side_lay = QVBoxLayout(self.sidebar)
        
        header_container = QWidget()
        hc_lay = QVBoxLayout(header_container)
        hc_lay.setContentsMargins(0, 30, 0, 10)

        # BRANDING (Circular Icon)
        circular_pix = get_circular_pixmap(self.icon_path, 80)
        if circular_pix:
            logo_label = QLabel()
            logo_label.setPixmap(circular_pix)
            logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            logo_label.setStyleSheet("border: 2px solid #3b82f6; border-radius: 43px; padding: 2px; background: #1e293b;")
            hc_lay.addWidget(logo_label, alignment=Qt.AlignmentFlag.AlignCenter)

        header = QLabel("ARRIANS")
        header.setStyleSheet("color: white; font-size: 32px; font-weight: 950; letter-spacing: 4px; margin-top: 10px;")
        sub_header = QLabel(f"EXPENSE MANAGER v{APP_VERSION}")
        sub_header.setStyleSheet("color: #60a5fa; font-size: 10px; font-weight: 800; letter-spacing: 2px; margin-bottom: 20px;")
        hc_lay.addWidget(header, alignment=Qt.AlignmentFlag.AlignCenter)
        hc_lay.addWidget(sub_header, alignment=Qt.AlignmentFlag.AlignCenter)
        side_lay.addWidget(header_container)
        
        side_lay.addSpacing(30)

        self.nav_items = [
            ("Dashboard", 0, "🏠"), 
            ("Transaction Ledger", 1, "📊"), 
            ("Budget Planner", 2, "🎯"), 
            ("Report Center", 3, "📥")
        ]
        self.nav_group = QButtonGroup(self)
        for name, idx, icon in self.nav_items:
            btn = QPushButton(f"   {icon}   {name}")
            btn.setObjectName("NavBtn")
            btn.setCheckable(True)
            if idx == 0: btn.setChecked(True)
            btn.clicked.connect(lambda ch, i=idx: self.switch_module(i))
            self.nav_group.addButton(btn)
            side_lay.addWidget(btn)

        side_lay.addStretch()

        footer_container = QFrame()
        footer_lay = QVBoxLayout(footer_container)
        footer_lay.setContentsMargins(20, 10, 20, 20)
        
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: #1e293b;")
        footer_lay.addWidget(line)
        
        creator_label = QLabel(f"Created By Muhammad Ahmed | v{APP_VERSION}", objectName="FooterText")
        creator_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer_lay.addWidget(creator_label)
        
        social_lay = QHBoxLayout()
        social_lay.setSpacing(10)
        social_lay.addStretch()
        
        # Gmail Button
        gmail_icon_path = resource_path("gmail.png")
        gmail_btn = QPushButton()
        if os.path.exists(gmail_icon_path):
            gmail_btn.setIcon(QIcon(gmail_icon_path))
            gmail_btn.setIconSize(QSize(20, 20))
        else:
            gmail_btn.setText("📧") # Fallback
        gmail_btn.setObjectName("SocialBtn")
        gmail_btn.setToolTip("Email me")
        gmail_btn.clicked.connect(lambda: webbrowser.open("mailto:muhammadahmed150290@gmail.com"))
        
        # LinkedIn Button
        linkedin_icon_path = resource_path("linkedin.png")
        linked_btn = QPushButton()
        if os.path.exists(linkedin_icon_path):
            linked_btn.setIcon(QIcon(linkedin_icon_path))
            linked_btn.setIconSize(QSize(20, 20))
        else:
            linked_btn.setText("🔗") # Fallback
        linked_btn.setObjectName("SocialBtn")
        linked_btn.setToolTip("LinkedIn Profile")
        linked_btn.clicked.connect(lambda: webbrowser.open("https://www.linkedin.com/in/muhammadxahmed/"))
        
        social_lay.addWidget(gmail_btn)
        social_lay.addWidget(linked_btn)
        social_lay.addStretch()
        
        footer_lay.addLayout(social_lay)
        side_lay.addWidget(footer_container)

        self.stack = QStackedWidget()
        self.main_layout.addWidget(self.sidebar)
        self.main_layout.addWidget(self.stack)

        self.init_dashboard()
        self.init_ledger()
        self.init_budget_planning()
        self.init_reports_center()

    def switch_module(self, index):
        self.stack.setCurrentIndex(index)
        self.refresh_all_data()

    def init_dashboard(self):
        page = QWidget(objectName="MainContent")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(40, 40, 40, 40)

        h_text = QVBoxLayout()
        greeting = QLabel("Dashboard Overview", styleSheet="font-size: 36px; font-weight: 900; color: white;")
        status_sub = QLabel(f"Arrians System Online | {datetime.now().strftime('%A, %b %d')}", 
                            styleSheet="color: #60a5fa; font-weight: bold; font-size: 13px; text-transform: uppercase;")
        h_text.addWidget(greeting)
        h_text.addWidget(status_sub)
        lay.addLayout(h_text)
        lay.addSpacing(30)

        m_lay = QHBoxLayout()
        self.val_net = self.create_metric_card("Total Balance", "#3b82f6", m_lay)
        self.val_inc = self.create_metric_card("Monthly Revenue", "#10b981", m_lay)
        self.val_exp = self.create_metric_card("Monthly Expense", "#f43f5e", m_lay)
        lay.addLayout(m_lay)
        lay.addSpacing(30)

        today_box = QFrame(objectName="StatCard")
        t_lay = QVBoxLayout(today_box)
        t_header = QHBoxLayout()
        t_header.addWidget(QLabel("TODAY'S EXPENSES", objectName="CardTitle"))
        self.val_today_total = QLabel("PKR 0", styleSheet="color: #f43f5e; font-weight: 900; font-size: 14px;")
        t_header.addStretch()
        t_header.addWidget(self.val_today_total)
        t_lay.addLayout(t_header)
        
        self.table_today = QTableWidget(0, 4)
        self.table_today.setHorizontalHeaderLabels(["Category", "Reference", "Amount", "Time"])
        self.table_today.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_today.setStyleSheet("background: transparent; border: 1px solid #334155; border-radius: 10px;")
        t_lay.addWidget(self.table_today)
        lay.addWidget(today_box, 1)
        self.stack.addWidget(page)

    def create_metric_card(self, title, color, layout):
        card = QFrame(objectName="StatCard")
        v = QVBoxLayout(card)
        t = QLabel(title, objectName="CardTitle")
        val = QLabel("0.00")
        val.setObjectName("CardValue")
        val.setStyleSheet(f"color: {color};")
        v.addWidget(t)
        v.addWidget(val)
        layout.addWidget(card)
        return val

    def init_ledger(self):
        page = QWidget(objectName="MainContent")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(40, 40, 40, 40)
        lay.addWidget(QLabel("Transaction Matrix", styleSheet="font-size: 28px; font-weight: 900; color: white;"))
        lay.addSpacing(20)
        
        action_bar = QFrame(objectName="StatCard")
        ab_lay = QHBoxLayout(action_bar)
        self.in_type = QComboBox()
        self.in_type.addItems(["Expense", "Income"])
        self.in_type.currentTextChanged.connect(self.update_ledger_categories)
        self.in_cat = QComboBox()
        self.in_amt = SmartDoubleSpinBox()
        self.in_amt.setRange(0, 99999999)
        self.in_amt.setPrefix("PKR ")
        self.in_note = QLineEdit(placeholderText="Reference Note")
        btn_add = QPushButton("Save Transaction")
        btn_add.setObjectName("PrimaryAction")
        btn_add.clicked.connect(self.add_transaction)

        ab_lay.addWidget(self.in_type); ab_lay.addWidget(self.in_cat)
        ab_lay.addWidget(self.in_amt); ab_lay.addWidget(self.in_note); ab_lay.addWidget(btn_add)
        lay.addWidget(action_bar)

        self.table_ledger = QTableWidget(0, 6)
        self.table_ledger.setHorizontalHeaderLabels(["ID", "Date", "Type", "Category", "Amount", "Manage"])
        self.table_ledger.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.table_ledger)
        self.stack.addWidget(page)
        self.update_ledger_categories("Expense")

    def update_ledger_categories(self, tx_type):
        self.in_cat.clear()
        self.in_cat.addItems(EXPENSE_CATS if tx_type == "Expense" else INCOME_CATS)

    def init_budget_planning(self):
        page = QWidget(objectName="MainContent")
        lay = QVBoxLayout(page); lay.setContentsMargins(40, 40, 40, 40)
        lay.addWidget(QLabel("Budgetary Thresholds", styleSheet="font-size: 28px; font-weight: 900; color: white;"))
        
        entry_box = QFrame(objectName="StatCard"); eb_lay = QHBoxLayout(entry_box)
        self.bud_cat = QComboBox()
        self.bud_val = SmartDoubleSpinBox()
        self.bud_val.setRange(0, 10000000)
        
        btn_save_bud = QPushButton("Set Limit")
        btn_save_bud.setObjectName("PrimaryAction")
        btn_save_bud.clicked.connect(self.update_budget_limit)
        
        eb_lay.addWidget(QLabel("Category:")); eb_lay.addWidget(self.bud_cat)
        eb_lay.addWidget(QLabel("Limit:")); eb_lay.addWidget(self.bud_val); eb_lay.addWidget(btn_save_bud)
        lay.addWidget(entry_box)

        self.scroll_budgets = QScrollArea(); self.scroll_budgets.setWidgetResizable(True)
        self.scroll_budgets.setStyleSheet("background: transparent; border: none;")
        self.scroll_content = QWidget(); self.bud_list_lay = QVBoxLayout(self.scroll_content)
        self.scroll_budgets.setWidget(self.scroll_content); lay.addWidget(self.scroll_budgets)
        self.stack.addWidget(page)

    def init_reports_center(self):
        page = QWidget(objectName="MainContent")
        lay = QVBoxLayout(page); lay.setContentsMargins(40, 40, 40, 40)
        lay.addWidget(QLabel("Financial Report Center", styleSheet="font-size: 28px; font-weight: 900; color: white;"))
        lay.addSpacing(30)

        filter_card = QFrame(objectName="StatCard"); f_lay = QVBoxLayout(filter_card)
        f_lay.addWidget(QLabel("SELECT TIME RANGE & FILTERS", objectName="CardTitle"))
        
        row1 = QHBoxLayout()
        self.rep_start = QDateEdit(calendarPopup=True); self.rep_start.setDate(date.today().replace(day=1))
        self.rep_end = QDateEdit(calendarPopup=True); self.rep_end.setDate(date.today())
        row1.addWidget(QLabel("From:")); row1.addWidget(self.rep_start); row1.addWidget(QLabel("To:")); row1.addWidget(self.rep_end)
        f_lay.addLayout(row1)
        
        row2 = QHBoxLayout()
        self.rep_type = QComboBox(); self.rep_type.addItems(["All Types", "Income", "Expense"])
        self.rep_type.currentTextChanged.connect(self.update_report_categories)
        self.rep_cat = QComboBox()
        row2.addWidget(QLabel("Type:")); row2.addWidget(self.rep_type); row2.addWidget(QLabel("Category:")); row2.addWidget(self.rep_cat)
        
        self.btn_preview_rep = QPushButton("Search Records"); self.btn_preview_rep.setObjectName("PrimaryAction")
        self.btn_preview_rep.clicked.connect(self.preview_report_data)
        self.btn_download_pdf = QPushButton("Export PDF"); self.btn_download_pdf.setObjectName("PrimaryAction")
        self.btn_download_pdf.setStyleSheet("background-color: #059669;"); self.btn_download_pdf.clicked.connect(self.export_report_pdf)
        
        row2.addStretch(); row2.addWidget(self.btn_preview_rep); row2.addWidget(self.btn_download_pdf)
        f_lay.addLayout(row2)
        
        lay.addWidget(filter_card); self.table_report_preview = QTableWidget(0, 5)
        self.table_report_preview.setHorizontalHeaderLabels(["Date", "Type", "Category", "Amount", "Note"])
        self.table_report_preview.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.table_report_preview); self.stack.addWidget(page); self.update_report_categories("All Types")

    def update_report_categories(self, rep_type):
        current_selection = self.rep_cat.currentText()
        self.rep_cat.clear(); self.rep_cat.addItem("All Categories")
        if rep_type == "All Types": self.rep_cat.addItems(sorted(list(set(EXPENSE_CATS + INCOME_CATS))))
        elif rep_type == "Income": self.rep_cat.addItems(INCOME_CATS)
        else: self.rep_cat.addItems(EXPENSE_CATS)
        if current_selection: self.rep_cat.setCurrentText(current_selection)

    def refresh_all_data(self):
        inc, exp = self.db.get_summary()
        self.val_net.setText(f"{self.currency} {(inc-exp):,.0f}")
        self.val_inc.setText(f"{self.currency} {inc:,.0f}")
        self.val_exp.setText(f"{self.currency} {exp:,.0f}")

        today_str = datetime.now().strftime("%Y-%m-%d")
        df_today = pd.read_sql(f"SELECT category, note, amount FROM records WHERE date='{today_str}' AND type='Expense'", self.db.conn)
        self.table_today.setRowCount(0); total_today = 0
        for i, row in df_today.iterrows():
            self.table_today.insertRow(i); self.table_today.setItem(i, 0, QTableWidgetItem(row['category']))
            self.table_today.setItem(i, 1, QTableWidgetItem(row['note'])); self.table_today.setItem(i, 2, QTableWidgetItem(f"{row['amount']:,.0f}"))
            self.table_today.setItem(i, 3, QTableWidgetItem("Today")); total_today += row['amount']
        self.val_today_total.setText(f"TOTAL TODAY: PKR {total_today:,.0f}")

        df_led = pd.read_sql("SELECT * FROM records ORDER BY id DESC LIMIT 50", self.db.conn)
        self.table_ledger.setRowCount(0)
        for i, row in df_led.iterrows():
            self.table_ledger.insertRow(i); self.table_ledger.setItem(i, 0, QTableWidgetItem(f"TRX-{row['id']:04d}"))
            self.table_ledger.setItem(i, 1, QTableWidgetItem(row['date'])); self.table_ledger.setItem(i, 2, QTableWidgetItem(row['type']))
            self.table_ledger.setItem(i, 3, QTableWidgetItem(row['category'])); self.table_ledger.setItem(i, 4, QTableWidgetItem(f"{row['amount']:,.0f}"))
            del_btn = QPushButton("🗑 Delete"); del_btn.setObjectName("DeleteAction")
            del_btn.clicked.connect(lambda ch, r_id=row['id']: self.delete_entry(r_id))
            self.table_ledger.setCellWidget(i, 5, del_btn)
        self.update_budget_view()

    def update_budget_view(self):
        for i in reversed(range(self.bud_list_lay.count())): 
            if self.bud_list_lay.itemAt(i).widget(): self.bud_list_lay.itemAt(i).widget().setParent(None)
        
        self.db.cursor.execute("SELECT category, monthly_limit FROM budgets")
        budgets = self.db.cursor.fetchall()
        
        self.bud_cat.clear(); self.bud_cat.addItems(sorted(EXPENSE_CATS))
        
        for cat, limit in budgets:
            if cat not in EXPENSE_CATS: continue
            if limit == 0: continue
            this_month = datetime.now().strftime("%Y-%m")
            spent_res = self.db.cursor.execute(f"SELECT SUM(amount) FROM records WHERE category=? AND type='Expense' AND date LIKE '{this_month}%'", (cat,)).fetchone()
            spent = spent_res[0] if spent_res and spent_res[0] else 0
            
            card = QFrame(objectName="StatCard"); cl = QVBoxLayout(card); h_lay = QHBoxLayout()
            h_lay.addWidget(QLabel(cat.upper(), styleSheet="color:white; font-weight:bold;")); h_lay.addStretch()
            h_lay.addWidget(QLabel(f"{spent:,.0f} / {limit:,.0f} PKR", styleSheet="color:#94a3b8; font-size: 11px;")); cl.addLayout(h_lay)
            pb = QProgressBar(); perc = int((spent/limit)*100) if limit > 0 else 0; pb.setValue(min(100, perc))
            if perc > 90: pb.setStyleSheet("QProgressBar::chunk { background-color: #ef4444; }")
            elif perc > 70: pb.setStyleSheet("QProgressBar::chunk { background-color: #f59e0b; }")
            cl.addWidget(pb); self.bud_list_lay.addWidget(card)

    def add_transaction(self):
        if self.in_amt.value() <= 0: return
        self.db.cursor.execute("INSERT INTO records (date, type, category, amount, note) VALUES (?,?,?,?,?)",
                              (datetime.now().strftime("%Y-%m-%d"), self.in_type.currentText(), self.in_cat.currentText(), self.in_amt.value(), self.in_note.text()))
        self.db.conn.commit(); self.in_note.clear(); self.in_amt.setValue(0); self.refresh_all_data()

    def update_budget_limit(self):
        self.db.cursor.execute("UPDATE budgets SET monthly_limit = ? WHERE category = ?", (self.bud_val.value(), self.bud_cat.currentText()))
        self.db.conn.commit(); self.refresh_all_data()

    def delete_entry(self, r_id):
        self.db.cursor.execute("DELETE FROM records WHERE id=?", (r_id,))
        self.db.conn.commit(); self.refresh_all_data()

    def get_filtered_report_df(self):
        start = self.rep_start.date().toString("yyyy-MM-dd")
        end = self.rep_end.date().toString("yyyy-MM-dd")
        type_filter = self.rep_type.currentText()
        cat_filter = self.rep_cat.currentText()
        query = "SELECT date, type, category, amount, note FROM records WHERE date BETWEEN ? AND ?"
        params = [start, end]
        if type_filter != "All Types":
            query += " AND type = ?"; params.append(type_filter)
        if cat_filter != "All Categories":
            query += " AND category = ?"; params.append(cat_filter)
        query += " ORDER BY date ASC"
        return pd.read_sql(query, self.db.conn, params=params)

    def preview_report_data(self):
        df = self.get_filtered_report_df(); self.table_report_preview.setRowCount(0)
        for i, row in df.iterrows():
            self.table_report_preview.insertRow(i)
            for j in range(5):
                val = str(row.iloc[j]) if j != 3 else f"{row.iloc[j]:,.2f}"
                self.table_report_preview.setItem(i, j, QTableWidgetItem(val))

    def export_report_pdf(self):
        if not HAS_REPORTLAB:
            QMessageBox.critical(self, "Dependency Missing", "Install reportlab: 'pip install reportlab'")
            return
        df = self.get_filtered_report_df()
        if df.empty:
            QMessageBox.warning(self, "No Data", "No transactions found for the selected criteria.")
            return

        start = self.rep_start.date().toString("yyyy-MM-dd")
        end = self.rep_end.date().toString("yyyy-MM-dd")
        cat_name = self.rep_cat.currentText()
        type_name = self.rep_type.currentText()
        
        filename_prefix = f"Report_{type_name}_{cat_name}".replace(" ", "_")
        default_filename = f"{filename_prefix}_({start}_to_{end}).pdf"
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Report", default_filename, "PDF Files (*.pdf)")
        
        if file_path:
            try:
                doc = SimpleDocTemplate(file_path, pagesize=A4); elements = []
                styles = getSampleStyleSheet()
                title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=20, textColor=colors.HexColor("#2563eb"), alignment=1, spaceAfter=10)
                sub_style = ParagraphStyle('Sub', parent=styles['Normal'], fontSize=10, alignment=1, spaceAfter=20)
                
                elements.append(Paragraph("ARRIANS EXPENSE MANAGEMENT SYSTEM", title_style))
                elements.append(Paragraph(f"Financial Report: {type_name} | {cat_name} | Date: {start} to {end}", sub_style))

                data = [["Date", "Type", "Category", "Amount (PKR)", "Note"]]
                total_amt = 0
                for _, row in df.iterrows():
                    data.append([row['date'], row['type'], row['category'], f"{row['amount']:,.2f}", row['note']])
                    total_amt += row['amount']

                table = Table(data, colWidths=[80, 60, 90, 100, 170])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('FONTSIZE', (0, 0), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ]))
                elements.append(table); elements.append(Spacer(1, 20))
                elements.append(Paragraph(f"<b>Summary Total:</b> PKR {total_amt:,.2f}", styles['Normal']))
                
                doc.build(elements)
                QMessageBox.information(self, "Success", f"Report saved to {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed: {str(e)}")

# --- SPLASH SCREEN ---
class SplashScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(450, 350)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        self.container = QFrame()
        self.container.setStyleSheet("""
            QFrame {
                background-color: #0f172a;
                border-radius: 20px;
                border: 2px solid #3b82f6;
            }
            QLabel { border: none; }
        """)
        
        inner_layout = QVBoxLayout(self.container)
        inner_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Logo
        self.logo = QLabel()
        if os.path.exists(icon_path):
            pix = get_circular_pixmap(icon_path, 100)
            if pix:
                self.logo.setPixmap(pix)
        inner_layout.addWidget(self.logo, alignment=Qt.AlignmentFlag.AlignCenter)
        
        inner_layout.addSpacing(20)
        
        title = QLabel("ARRIANS")
        title.setStyleSheet("color: white; font-size: 32px; font-weight: 900; letter-spacing: 4px;")
        inner_layout.addWidget(title, alignment=Qt.AlignmentFlag.AlignCenter)
        
        sub = QLabel("EXPENSE MANAGER")
        sub.setStyleSheet("color: #60a5fa; font-size: 12px; font-weight: bold; letter-spacing: 6px;")
        inner_layout.addWidget(sub, alignment=Qt.AlignmentFlag.AlignCenter)
        
        inner_layout.addSpacing(40)
        
        self.progress = QProgressBar()
        self.progress.setFixedWidth(300)
        self.progress.setFixedHeight(6)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet("""
            QProgressBar { background-color: #1e293b; border-radius: 3px; }
            QProgressBar::chunk { background-color: #3b82f6; border-radius: 3px; }
        """)
        inner_layout.addWidget(self.progress, alignment=Qt.AlignmentFlag.AlignCenter)
        
        self.status = QLabel("Initializing...")
        self.status.setStyleSheet("color: #64748b; font-size: 10px; margin-top: 5px;")
        inner_layout.addWidget(self.status, alignment=Qt.AlignmentFlag.AlignCenter)
        
        layout.addWidget(self.container)

    def update_progress(self, val):
        self.progress.setValue(val)
        if val < 30: self.status.setText("Loading Database...")
        elif val < 60: self.status.setText("Configuring UI...")
        elif val < 90: self.status.setText("Starting Services...")
        else: self.status.setText("Ready")

if __name__ == "__main__":
    # --- LOGGING SETUP ---
    try:
        app_data = os.environ.get('LOCALAPPDATA', os.path.expanduser('~'))
        log_dir = os.path.join(app_data, 'ArriansExpenseManager')
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        logging.basicConfig(
            filename=os.path.join(log_dir, 'arrians_debug.log'),
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
    except Exception:
        pass # Fallback if logging setup fails

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    
    # Splash Screen Logic
    splash = SplashScreen()
    splash.show()
    
    main_window = None
    
    def start_main():
        global main_window
        main_window = ArriansExpenseManager()
        main_window.showMaximized()
        splash.close()
        
    timer = QTimer()
    progress = 0
    
    def tick():
        global progress
        progress += 2
        splash.update_progress(progress)
        if progress >= 100:
            timer.stop()
            start_main()
            
    timer.timeout.connect(tick)
    timer.start(30)
    
    sys.exit(app.exec())
