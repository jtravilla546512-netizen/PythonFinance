import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import json
import os
from datetime import datetime
from enum import Enum
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.dates as mdates
from tkcalendar import DateEntry


# 1. Data Structures
class TransactionType(Enum):
    INCOME = "Income"
    EXPENSE = "Expense"


class Category(Enum):
    # Income Categories
    SALARY = "Salary"
    BUSINESS = "Business"
    INVESTMENTS = "Investments"
    GIFTS = "Gifts"
    
    # Expense Categories
    FOOD = "Food"
    HOUSING = "Housing"
    TRANSPORT = "Transport"
    UTILITIES = "Utilities"
    ENTERTAINMENT = "Entertainment"
    SHOPPING = "Shopping"
    HEALTH = "Health"
    EDUCATION = "Education"
    
    # Universal
    OTHER = "Other"
    
    def get_color(self):
        """Return color for each category"""
        colors = {
            'Salary': '#64C864',
            'Business': '#64FF64',
            'Investments': '#329632',
            'Gifts': '#96FF96',
            
            'Food': '#FF6464',
            'Housing': '#C83232',
            'Transport': '#6464FF',
            'Utilities': '#64C8FF',
            'Entertainment': '#FFA500',
            'Shopping': '#FF69B4',
            'Health': '#FF3232',
            'Education': '#9664FF',
            
            'Other': '#808080',
        }
        return colors.get(self.value, '#808080')
    
    @staticmethod
    def get_categories_for_type(trans_type):
        """Get categories based on transaction type"""
        if trans_type == TransactionType.INCOME:
            return [Category.SALARY, Category.BUSINESS, Category.INVESTMENTS, 
                    Category.GIFTS, Category.OTHER]
        else:
            return [Category.FOOD, Category.HOUSING, Category.TRANSPORT, 
                    Category.UTILITIES, Category.ENTERTAINMENT, Category.SHOPPING,
                    Category.HEALTH, Category.EDUCATION, Category.OTHER]


class Transaction:
    """Represents a single financial transaction"""
    
    def __init__(self, description, amount, trans_type, category=None, date=None):
        self.description = description
        self.amount = float(amount)
        self.trans_type = trans_type
        self.category = category if category else Category.OTHER
        # Store exact timestamp (date and time)
        self.date = date if date else datetime.now()
    
    def to_dict(self):
        """Convert transaction to dictionary for JSON serialization"""
        return {
            'description': self.description,
            'amount': self.amount,
            'trans_type': self.trans_type.value,
            'category': self.category.value,
            'date': self.date.isoformat()
        }
    
    @staticmethod
    def from_dict(data):
        """Create transaction from dictionary"""
        category = Category.OTHER
        if 'category' in data:
            try:
                category = Category(data['category'])
            except ValueError:
                category = Category.OTHER
        
        return Transaction(
            description=data['description'],
            amount=data['amount'],
            trans_type=TransactionType.INCOME if data['trans_type'] == 'Income' else TransactionType.EXPENSE,
            category=category,
            date=datetime.fromisoformat(data['date'])
        )


# 2. Application State and Logic
class FinanceApp:
    """Main finance tracker application"""
    
    DATA_FILE = "finance_data.json"
    
    def __init__(self):
        self.transactions = []
        self.load_data()
        
        # Create main window
        self.root = tk.Tk()
        self.root.title("Python Finance Tracker")
        self.root.geometry("1000x750")
        self.root.protocol("WM_DELETE_WINDOW", self.on_exit)
        
        # Input variables
        self.input_desc = tk.StringVar()
        self.input_amount = tk.StringVar()
        self.input_type = tk.StringVar(value=TransactionType.EXPENSE.value)
        self.input_category = tk.StringVar(value=Category.FOOD.value)
        self.input_date = None  # Will be DateEntry widget
        self.category_combo = None  # Will be Combobox widget
        
        # Current tab
        self.current_tab = tk.StringVar(value="Transactions")
        
        # Editing state
        self.editing_index = None
        
        self.create_ui()
    
    def save_data(self):
        """Save transactions to JSON file"""
        try:
            with open(self.DATA_FILE, 'w') as f:
                data = {
                    'transactions': [t.to_dict() for t in self.transactions]
                }
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving data: {e}")
    
    def load_data(self):
        """Load transactions from JSON file"""
        if os.path.exists(self.DATA_FILE):
            try:
                with open(self.DATA_FILE, 'r') as f:
                    data = json.load(f)
                    self.transactions = [Transaction.from_dict(t) for t in data.get('transactions', [])]
            except Exception as e:
                print(f"Error loading data: {e}")
                self.transactions = []
        else:
            self.transactions = []
    
    def on_exit(self):
        """Save data when closing application"""
        self.save_data()
        self.root.destroy()
    
    def create_ui(self):
        """Create the main UI"""
        # Top Navigation
        nav_frame = ttk.Frame(self.root, padding="10")
        nav_frame.pack(fill=tk.X)
        
        ttk.Radiobutton(
            nav_frame, 
            text="📝 Transactions", 
            variable=self.current_tab, 
            value="Transactions",
            command=self.switch_tab
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Radiobutton(
            nav_frame, 
            text="📈 Analytics", 
            variable=self.current_tab, 
            value="Analytics",
            command=self.switch_tab
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(self.root, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)
        
        # Content Frame (will switch between tabs)
        self.content_frame = ttk.Frame(self.root, padding="10")
        self.content_frame.pack(fill=tk.BOTH, expand=True)
        
        # Show initial tab
        self.switch_tab()
    
    def switch_tab(self):
        """Switch between tabs"""
        # Clear current content
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        # Show appropriate tab
        if self.current_tab.get() == "Transactions":
            self.show_transactions_ui()
        else:
            self.show_graph_ui()
    
    def show_transactions_ui(self):
        """Show transactions tab UI"""
        # --- INPUT SECTION ---
        title = "Edit Transaction" if self.editing_index is not None else "Add New Transaction"
        input_frame = ttk.LabelFrame(self.content_frame, text=title, padding="10")
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Date, Description and Amount
        row1 = ttk.Frame(input_frame)
        row1.pack(fill=tk.X, pady=5)
        
        ttk.Label(row1, text="Date:").pack(side=tk.LEFT, padx=(0, 5))
        self.input_date = DateEntry(row1, width=12, background='darkblue',
                                     foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.input_date.pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Label(row1, text="Description:").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Entry(row1, textvariable=self.input_desc, width=30).pack(side=tk.LEFT, padx=(0, 15))
        
        ttk.Label(row1, text="Amount:").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Entry(row1, textvariable=self.input_amount, width=15).pack(side=tk.LEFT)
        
        # Type, Category and Action Buttons
        row2 = ttk.Frame(input_frame)
        row2.pack(fill=tk.X, pady=5)
        
        ttk.Radiobutton(
            row2, 
            text="Income", 
            variable=self.input_type, 
            value=TransactionType.INCOME.value,
            command=self.on_type_changed
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Radiobutton(
            row2, 
            text="Expense", 
            variable=self.input_type, 
            value=TransactionType.EXPENSE.value,
            command=self.on_type_changed
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Label(row2, text="Category:").pack(side=tk.LEFT, padx=(20, 5))
        
        # Category dropdown
        trans_type = TransactionType.INCOME if self.input_type.get() == TransactionType.INCOME.value else TransactionType.EXPENSE
        categories = Category.get_categories_for_type(trans_type)
        category_values = [cat.value for cat in categories]
        
        self.category_combo = ttk.Combobox(row2, textvariable=self.input_category, 
                                      values=category_values, state='readonly', width=15)
        self.category_combo.pack(side=tk.LEFT, padx=(0, 20))
        
        # Add/Update button
        btn_text = "Update" if self.editing_index is not None else "Add"
        ttk.Button(row2, text=btn_text, command=self.add_or_update_transaction).pack(side=tk.LEFT, padx=(0, 5))
        
        # Cancel button (only when editing)
        if self.editing_index is not None:
            ttk.Button(row2, text="Cancel", command=self.cancel_edit).pack(side=tk.LEFT)
        
        # --- BALANCE DISPLAY ---
        total_balance = self.calculate_balance()
        balance_label = ttk.Label(
            self.content_frame, 
            text=f"Balance: ${total_balance:.2f}",
            font=('Arial', 16, 'bold')
        )
        balance_label.pack(pady=10)
        
        # --- HISTORY LIST ---
        list_frame = ttk.LabelFrame(self.content_frame, text="Transaction History", padding="10")
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create Treeview
        columns = ('Date', 'Category', 'Type', 'Amount', 'Description')
        self.tree = ttk.Treeview(list_frame, columns=columns, show='tree headings', height=15)
        
        # Define column headings
        self.tree.heading('#0', text='')
        self.tree.heading('Date', text='Date & Time')
        self.tree.heading('Category', text='Category')
        self.tree.heading('Type', text='Type')
        self.tree.heading('Amount', text='Amount')
        self.tree.heading('Description', text='Description')
        
        # Define column widths
        self.tree.column('#0', width=0, stretch=tk.NO)
        self.tree.column('Date', width=130)
        self.tree.column('Category', width=100)
        self.tree.column('Type', width=70)
        self.tree.column('Amount', width=90)
        self.tree.column('Description', width=250)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Populate tree (newest first)
        for idx, trans in enumerate(reversed(self.transactions)):
            date_str = trans.date.strftime("%Y-%m-%d %H:%M")
            category_str = trans.category.value
            type_str = trans.trans_type.value
            amount_str = f"${trans.amount:.2f}"
            
            # Color code based on type
            tag = 'income' if trans.trans_type == TransactionType.INCOME else 'expense'
            
            self.tree.insert('', tk.END, iid=str(idx), 
                           values=(date_str, category_str, type_str, amount_str, trans.description), 
                           tags=(tag,))
        
        # Configure tags for colors
        self.tree.tag_configure('income', foreground='green')
        self.tree.tag_configure('expense', foreground='red')
        
        # Action buttons
        btn_frame = ttk.Frame(list_frame)
        btn_frame.pack(pady=(10, 0))
        
        ttk.Button(btn_frame, text="✏ Edit Selected", command=self.edit_transaction).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🗑 Delete Selected", command=self.delete_transaction).pack(side=tk.LEFT, padx=5)
    
    def show_graph_ui(self):
        """Show analytics graph tab"""
        graph_frame = ttk.Frame(self.content_frame)
        graph_frame.pack(fill=tk.BOTH, expand=True)
        
        # === BALANCE HISTORY ===
        ttk.Label(graph_frame, text="Balance History", font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Sort transactions by timestamp
        sorted_trans = sorted(self.transactions, key=lambda t: t.date)
        
        # Calculate running balance
        dates = []
        balances = []
        running_balance = 0.0
        
        for trans in sorted_trans:
            if trans.trans_type == TransactionType.INCOME:
                running_balance += trans.amount
            else:
                running_balance -= trans.amount
            
            dates.append(trans.date)
            balances.append(running_balance)
        
        # Create matplotlib figure for line chart
        fig = Figure(figsize=(9, 3.5), dpi=100)
        ax = fig.add_subplot(111)
        
        if dates:
            ax.plot(dates, balances, linewidth=2, color='lightblue', marker='o', markersize=4)
            ax.set_xlabel('Date & Time')
            ax.set_ylabel('Balance ($)')
            ax.set_title('Balance Over Time')
            ax.grid(True, alpha=0.3)
            
            # Format x-axis dates
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d\n%H:%M'))
            fig.autofmt_xdate()
        else:
            ax.text(0.5, 0.5, 'No transactions yet. Add some data to see the graph!', 
                   horizontalalignment='center', verticalalignment='center',
                   transform=ax.transAxes, fontsize=12)
        
        # Embed in tkinter
        canvas = FigureCanvasTkAgg(fig, master=graph_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.X, padx=10)
        
        # === EXPENSE BREAKDOWN ===
        ttk.Separator(graph_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=15)
        
        breakdown_frame = ttk.Frame(graph_frame)
        breakdown_frame.pack(fill=tk.BOTH, expand=True, padx=10)
        
        ttk.Label(breakdown_frame, text="Expense Breakdown", font=('Arial', 14, 'bold')).pack(pady=5)
        
        # Calculate category totals for expenses
        category_totals = {}
        total_expenses = 0.0
        
        for trans in self.transactions:
            if trans.trans_type == TransactionType.EXPENSE:
                cat = trans.category.value
                category_totals[cat] = category_totals.get(cat, 0.0) + trans.amount
                total_expenses += trans.amount
        
        if total_expenses > 0:
            content_frame = ttk.Frame(breakdown_frame)
            content_frame.pack(fill=tk.BOTH, expand=True)
            
            # Pie chart on left
            pie_frame = ttk.Frame(content_frame)
            pie_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            
            fig_pie = Figure(figsize=(4, 4), dpi=100)
            ax_pie = fig_pie.add_subplot(111)
            
            # Sort categories by amount
            sorted_cats = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)
            labels = [cat for cat, _ in sorted_cats]
            sizes = [amount for _, amount in sorted_cats]
            colors = [Category(cat).get_color() for cat in labels]
            
            ax_pie.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
            ax_pie.axis('equal')
            
            canvas_pie = FigureCanvasTkAgg(fig_pie, master=pie_frame)
            canvas_pie.draw()
            canvas_pie.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            
            # Legend on right
            legend_frame = ttk.Frame(content_frame)
            legend_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=20)
            
            ttk.Label(legend_frame, text="Categories:", font=('Arial', 11, 'bold')).pack(pady=5)
            
            for cat, amount in sorted_cats:
                percentage = (amount / total_expenses) * 100.0
                
                item_frame = ttk.Frame(legend_frame)
                item_frame.pack(fill=tk.X, pady=2)
                
                # Color box
                color_canvas = tk.Canvas(item_frame, width=16, height=16, highlightthickness=0)
                color_canvas.pack(side=tk.LEFT, padx=(0, 5))
                color_canvas.create_rectangle(0, 0, 16, 16, fill=Category(cat).get_color(), outline='black')
                
                # Label
                ttk.Label(item_frame, text=f"{cat} ({percentage:.1f}%)").pack(side=tk.LEFT)
                ttk.Label(item_frame, text=f"${amount:.2f}").pack(side=tk.RIGHT)
        else:
            ttk.Label(breakdown_frame, text="No expenses to show.", 
                     font=('Arial', 10)).pack(pady=20)
    
    def calculate_balance(self):
        """Calculate total balance"""
        balance = 0.0
        for trans in self.transactions:
            if trans.trans_type == TransactionType.INCOME:
                balance += trans.amount
            else:
                balance -= trans.amount
        return balance
    
    def on_type_changed(self):
        """Handle transaction type change - update category options"""
        trans_type = TransactionType.INCOME if self.input_type.get() == TransactionType.INCOME.value else TransactionType.EXPENSE
        categories = Category.get_categories_for_type(trans_type)
        
        # Update combobox values
        if self.category_combo:
            category_values = [cat.value for cat in categories]
            self.category_combo['values'] = category_values
        
        # Set default category for the type
        if trans_type == TransactionType.INCOME:
            self.input_category.set(Category.SALARY.value)
        else:
            self.input_category.set(Category.FOOD.value)
    
    def add_or_update_transaction(self):
        """Add new transaction or update existing one"""
        desc = self.input_desc.get().strip()
        amount_str = self.input_amount.get().strip()
        
        # Validation
        if not desc:
            messagebox.showerror("Error", "Description cannot be empty!")
            return
        
        try:
            amount = float(amount_str)
            if amount <= 0:
                messagebox.showerror("Error", "Amount must be greater than 0!")
                return
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid amount!")
            return
        
        # Get transaction details
        trans_type = TransactionType.INCOME if self.input_type.get() == TransactionType.INCOME.value else TransactionType.EXPENSE
        category = Category(self.input_category.get())
        
        # Handle date and time
        selected_date = self.input_date.get_date()
        
        if self.editing_index is not None:
            # Editing: preserve original time
            original_time = self.transactions[self.editing_index].date.time()
            full_datetime = datetime.combine(selected_date, original_time)
        else:
            # Adding new: use current time
            full_datetime = datetime.combine(selected_date, datetime.now().time())
        
        # Create transaction
        new_trans = Transaction(desc, amount, trans_type, category, full_datetime)
        
        if self.editing_index is not None:
            # Update existing
            self.transactions[self.editing_index] = new_trans
            self.editing_index = None
        else:
            # Add new
            self.transactions.append(new_trans)
        
        self.save_data()
        
        # Clear inputs
        self.input_desc.set("")
        self.input_amount.set("")
        self.input_date.set_date(datetime.now().date())
        
        # Refresh UI
        self.switch_tab()
    
    def edit_transaction(self):
        """Edit selected transaction"""
        if not hasattr(self, 'tree'):
            return
        
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a transaction to edit!")
            return
        
        # Get the index (remembering we reversed the list for display)
        selected_idx = int(selected[0])
        actual_idx = len(self.transactions) - 1 - selected_idx
        
        # Set editing mode
        self.editing_index = actual_idx
        
        # Populate fields
        trans = self.transactions[actual_idx]
        self.input_desc.set(trans.description)
        self.input_amount.set(str(trans.amount))
        self.input_type.set(trans.trans_type.value)
        self.input_category.set(trans.category.value)
        
        # Refresh UI to show "Edit Transaction" header and Update button
        self.switch_tab()
        
        # Set the date in the DateEntry widget
        if self.input_date:
            self.input_date.set_date(trans.date.date())
    
    def cancel_edit(self):
        """Cancel editing mode"""
        self.editing_index = None
        self.input_desc.set("")
        self.input_amount.set("")
        self.input_date.set_date(datetime.now().date())
        self.switch_tab()
    
    def delete_transaction(self):
        """Delete selected transaction"""
        if not hasattr(self, 'tree'):
            return
        
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a transaction to delete!")
            return
        
        # Get the index (remembering we reversed the list for display)
        selected_idx = int(selected[0])
        actual_idx = len(self.transactions) - 1 - selected_idx
        
        # Confirm deletion
        trans = self.transactions[actual_idx]
        if messagebox.askyesno("Confirm Delete", f"Delete transaction: {trans.description} (${trans.amount:.2f})?"):
            # If deleting the item being edited, exit edit mode
            if self.editing_index == actual_idx:
                self.editing_index = None
                self.input_desc.set("")
                self.input_amount.set("")
            elif self.editing_index is not None and actual_idx < self.editing_index:
                # Adjust editing index if we delete something before it
                self.editing_index -= 1
            
            self.transactions.pop(actual_idx)
            self.save_data()
            self.switch_tab()  # Refresh UI
    
    def run(self):
        """Run the application"""
        self.root.mainloop()


# Main entry point
def main():
    app = FinanceApp()
    app.run()


if __name__ == "__main__":
    main()
