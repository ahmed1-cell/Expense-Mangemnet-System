# Arrians Expense Management System

A professional, dark-themed desktop application for managing personal finances, tracking expenses, and planning budgets. Built with Python and PyQt6.

## 👤 Developer

**Sole Developer:** Muhammad Ahmed  
*Created v1.0.0*

## 🚀 Features

*   **Dashboard Overview:** Real-time summary of total balance, monthly revenue, and expenses.
*   **Transaction Ledger:** Record income and expenses with categories, amounts, and notes.
*   **Budget Planner:** Set monthly limits for specific categories and visualize spending with progress bars.
*   **Report Center:** Generate detailed financial reports filtered by date range, type, and category.
*   **PDF Export:** Export financial reports to professional PDF documents.
*   **Data Persistence:** Uses SQLite for reliable local data storage.
*   **Modern UI:** Features a custom "Arrians v1.0 Professional Dark" theme.

## 🛠️ Installation

### Prerequisites
*   Python 3.8 or higher

### Install Dependencies
Run the following command to install the required libraries:

```bash
pip install PyQt6 pandas reportlab
```

*Note: `reportlab` is required for the PDF export functionality.*

## ▶️ Usage

1.  Navigate to the project directory.
2.  Run the application:

```bash
python app.py
```

3.  The application will launch with a splash screen before opening the main dashboard.

## 📂 Project Structure

*   `app.py`: The main application entry point containing UI logic, database handling, and business logic.
*   `icon.jpg`: Application icon (required for branding).
*   `arrians_expense_v1.db`: SQLite database (automatically created in your local AppData folder).

## 📞 Contact

*   **Email:** muhammadahmed150290@gmail.com
*   **LinkedIn:** Muhammad Ahmed

---
&copy; 2024 Arrians Expense Management System. All rights reserved.
