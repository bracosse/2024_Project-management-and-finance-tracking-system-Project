import sqlite3
from flask import Flask, render_template, request, redirect, url_for, jsonify
from datetime import datetime, timedelta
from dotenv import load_dotenv
import requests
import os
import google.generativeai as genai


genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
model = genai.GenerativeModel('gemini-pro')
def gemini_request(prompt):
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Error using gemini api: {e}")
        return "There was an error while processing your request."
    


load_dotenv()

app = Flask(__name__)

def get_db_connection():
    conn = sqlite3.connect('projects.db')
    conn.row_factory = sqlite3.Row
    return conn


def get_exchange_rate(from_currency, to_currency='PLN'):
    if from_currency == to_currency:
        return 1.0
    try:
         response = requests.get(f'https://api.frankfurter.app/latest?from={from_currency}&to={to_currency}')
         response.raise_for_status() # Raise HTTPError for bad responses (4xx or 5xx)
         data = response.json()
         return data['rates'][to_currency]
    except requests.exceptions.RequestException as e:
         print(f"Error fetching exchange rate: {e}")
         return 1.0 # Return a default rate of 1 if API fails

def convert_to_pln(amount, currency):
    return float(amount) * get_exchange_rate(currency)


@app.route('/api/dashboard-data')
def dashboard_data():
    conn = get_db_connection()
    
    # Get projects data
    projects = conn.execute('SELECT * FROM projects').fetchall()
    total_income = 0
    total_expenses = 0
    monthly_data = {}
    upcoming_payments = []
    
    for project in projects:
        # Calculate income
        incomes = conn.execute('SELECT * FROM income WHERE project_id = ?', 
                             (project['id'],)).fetchall()
        for income in incomes:
            amount_pln = convert_to_pln(income['amount'], income['currency'])
            total_income += amount_pln
            month_key = datetime.strptime(income['date'], '%Y-%m-%d').strftime('%Y-%m')
            if month_key not in monthly_data:
                monthly_data[month_key] = {'income': 0, 'expenses': 0}
            monthly_data[month_key]['income'] += amount_pln
            upcoming_payments.append({
                'type': 'income',
                'project_name': project['name'],
                'date': income['date'],
                'amount': amount_pln,
                'currency': 'PLN'
            })

        # Calculate expenses
        expenses = conn.execute('SELECT * FROM expenses WHERE project_id = ?',
                              (project['id'],)).fetchall()
        for expense in expenses:
            amount_pln = convert_to_pln(expense['amount'], expense['currency'])
            total_expenses += amount_pln
            month_key = datetime.strptime(expense['date'], '%Y-%m-%d').strftime('%Y-%m')
            if month_key not in monthly_data:
                monthly_data[month_key] = {'income': 0, 'expenses': 0}
            monthly_data[month_key]['expenses'] += amount_pln
            upcoming_payments.append({
                'type': 'expense',
                'project_name': project['name'],
                'date': expense['date'],
                'amount': amount_pln,
                'currency': 'PLN'
            })

    # Format monthly data for charts
    monthly_chart_data = [
        {
            'month': k,
            'income': round(v['income'], 2),
            'expenses': round(v['expenses'], 2),
            'profit': round(v['income'] - v['expenses'], 2)
        }
        for k, v in sorted(monthly_data.items())
    ]
    
    # Sort upcoming payments by date
    upcoming_payments.sort(key=lambda x: datetime.strptime(x['date'], '%Y-%m-%d'))


    conn.close()

    return jsonify({
        'total_income': round(total_income, 2),
        'total_expenses': round(total_expenses, 2),
        'profit_loss': round(total_income - total_expenses, 2),
        'monthly_data': monthly_chart_data,
        'upcoming_payments': upcoming_payments,
    })

@app.route('/')
def index():
    return render_template('dashboard.html')

@app.route('/projects')
def projects():
    conn = get_db_connection()
    projects = conn.execute('SELECT * FROM projects').fetchall()
    conn.close()
    return render_template('projects.html', projects=projects)

@app.route('/project/<int:project_id>')
def project(project_id):
    conn = get_db_connection()
    project = conn.execute('SELECT * FROM projects WHERE id = ?', 
                         (project_id,)).fetchone()
    incomes = conn.execute('SELECT * FROM income WHERE project_id = ?',
                          (project_id,)).fetchall()
    expenses = conn.execute('SELECT * FROM expenses WHERE project_id = ?',
                          (project_id,)).fetchall()
    conn.close()
    
    total_income = sum(convert_to_pln(i['amount'], i['currency']) 
                      for i in incomes)
    total_expenses = sum(convert_to_pln(e['amount'], e['currency'])
                        for e in expenses)
    
    return render_template('project.html',
                         project=project,
                         incomes=incomes,
                         expenses=expenses,
                         total_income=total_income,
                         total_expenses=total_expenses,
                         profit_loss=total_income - total_expenses)

@app.route('/add_project', methods=['GET', 'POST'])
def add_project():
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        start_date = request.form['start_date']
        end_date = request.form['end_date']
        
        conn = get_db_connection()
        conn.execute('INSERT INTO projects (name, description, start_date, end_date) '
                    'VALUES (?, ?, ?, ?)',
                    (name, description, start_date, end_date))
        conn.commit()
        conn.close()
        
        return redirect(url_for('projects'))
    
    return render_template('add_project.html')

@app.route('/project/<int:project_id>/add_income', methods=['GET', 'POST'])
def add_income(project_id):
    if request.method == 'POST':
        type_ = request.form['type']
        date = request.form['date']
        amount = request.form['amount']
        currency = request.form['currency']
        invoice_id = request.form['invoice_id']
        
        conn = get_db_connection()
        conn.execute('INSERT INTO income (project_id, type, date, amount, currency, invoice_id) '
                    'VALUES (?, ?, ?, ?, ?, ?)',
                    (project_id, type_, date, amount, currency, invoice_id))
        conn.commit()
        conn.close()
        
        return redirect(url_for('project', project_id=project_id))
    
    return render_template('add_income_expense.html', 
                         action="Income", 
                         project_id=project_id)

@app.route('/project/<int:project_id>/add_expense', methods=['GET', 'POST'])
def add_expense(project_id):
    if request.method == 'POST':
        type_ = request.form['type']
        date = request.form['date']
        amount = request.form['amount']
        currency = request.form['currency']
        invoice_id = request.form['invoice_id']

        conn = get_db_connection()
        conn.execute('INSERT INTO expenses (project_id, type, date, amount, currency, invoice_id) '
                    'VALUES (?, ?, ?, ?, ?, ?)',
                    (project_id, type_, date, amount, currency, invoice_id))
        conn.commit()
        conn.close()
        
        return redirect(url_for('project', project_id=project_id))
    
    return render_template('add_income_expense.html', 
                         action="Expense", 
                         project_id=project_id)

@app.route('/expenses', methods=['GET', 'POST'])
def expenses():
    conn = get_db_connection()
    
    if request.method == 'POST':
        type_ = request.form['type']
        date = request.form['date']
        amount = request.form['amount']
        currency = request.form['currency']
        
        conn.execute('INSERT INTO general_expenses (type, date, amount, currency) '
                     'VALUES (?, ?, ?, ?)',
                    (type_, date, amount, currency))
        conn.commit()

    expenses = conn.execute('SELECT * FROM general_expenses').fetchall()
    total_expenses = sum(convert_to_pln(expense['amount'], expense['currency'])
                            for expense in expenses)

    conn.close()
    
    return render_template('expenses.html', expenses=expenses, total_expenses=total_expenses)


@app.route('/api/unified-data')
def unified_data():
    conn = get_db_connection()
    
    # Fetch all project data
    projects = conn.execute('SELECT id, name FROM projects').fetchall()
    project_map = {project['id']: project['name'] for project in projects}

    # Fetch all income data
    income_data = conn.execute('SELECT id, project_id, type, date, amount, currency FROM income').fetchall()
    formatted_income = [{
        'id': i['id'],
        'date': i['date'],
        'project_name': project_map.get(i['project_id'], 'N/A'),
        'type': i['type'],
        'amount': convert_to_pln(i['amount'], i['currency']),
        'currency': 'PLN',
         'source': 'income'
    } for i in income_data]

    # Fetch all expenses data
    expense_data = conn.execute('SELECT id, project_id, type, date, amount, currency FROM expenses').fetchall()
    formatted_expenses = [{
        'id': e['id'],
        'date': e['date'],
        'project_name': project_map.get(e['project_id'], 'N/A'),
        'type': e['type'],
         'amount': convert_to_pln(e['amount'], e['currency']),
         'currency': 'PLN',
          'source': 'expense'
    } for e in expense_data]

    # Fetch all general expenses data
    general_expense_data = conn.execute('SELECT id, type, date, amount, currency FROM general_expenses').fetchall()
    formatted_general_expenses = [{
        'id': ge['id'],
        'date': ge['date'],
        'project_name': 'General Expense',
        'type': ge['type'],
       'amount': convert_to_pln(ge['amount'], ge['currency']),
       'currency': 'PLN',
        'source': 'general_expense'
    } for ge in general_expense_data]

    combined_data = formatted_income + formatted_expenses + formatted_general_expenses
    
    # Sort by date
    combined_data.sort(key=lambda x: datetime.strptime(x['date'], '%Y-%m-%d'))
    
    conn.close()
    
    return jsonify(combined_data)

@app.route('/unified')
def unified():
    return render_template('unified_income_expense.html')
    
@app.route('/api/report-data')
def report_data():
    conn = get_db_connection()

    # Fetch all income data
    income_data = conn.execute('SELECT date, amount, currency, project_id FROM income').fetchall()
    formatted_income = [{
        'date': i['date'],
        'amount': convert_to_pln(i['amount'], i['currency']),
        'project_id': i['project_id'],
    } for i in income_data]
    
    # Fetch all expense data - store as positive numbers
    expense_data = conn.execute('SELECT date, amount, currency, project_id FROM expenses').fetchall()
    formatted_expenses = [{
        'date': e['date'],
        'amount': abs(convert_to_pln(e['amount'], e['currency'])),  # Use abs() to ensure positive
        'project_id': e['project_id'],
    } for e in expense_data]
    
    # Fetch all general expense data - store as positive numbers
    general_expense_data = conn.execute('SELECT date, amount, currency FROM general_expenses').fetchall()
    formatted_general_expenses = [{
        'date': ge['date'],
        'amount': abs(convert_to_pln(ge['amount'], ge['currency'])),  # Use abs() to ensure positive
    } for ge in general_expense_data]
     
    combined_data = formatted_income + formatted_expenses + formatted_general_expenses

    monthly_data = {}
    yearly_data = {}
    
    for item in combined_data:
        date_obj = datetime.strptime(item['date'], '%Y-%m-%d')
        month_key = date_obj.strftime('%Y-%m')
        year_key = date_obj.strftime('%Y')

        amount = item['amount']
        if month_key not in monthly_data:
            monthly_data[month_key] = {'income': 0, 'expenses': 0}
        if year_key not in yearly_data:
            yearly_data[year_key] = {'income': 0, 'expenses': 0}

        # Check if this item is from income or expenses based on the original lists
        is_income = item in formatted_income
        if is_income:
            monthly_data[month_key]['income'] += amount
            yearly_data[year_key]['income'] += amount
        else:
            monthly_data[month_key]['expenses'] += amount
            yearly_data[year_key]['expenses'] += amount

    project_based_data = {}
    for item in formatted_income + formatted_expenses:
        project_id = item['project_id'] if 'project_id' in item else None
        if project_id not in project_based_data:
            project_based_data[project_id] = {'income': 0, 'expenses': 0}
        
        # Check if this item is from income or expenses
        is_income = item in formatted_income
        if is_income:
            project_based_data[project_id]['income'] += item['amount']
        else:
            project_based_data[project_id]['expenses'] += item['amount']

    # Format monthly data for charts
    monthly_chart_data = [
        {
            'month': k,
            'income': round(v['income'], 2),
            'expenses': round(v['expenses'], 2),
            'profit': round(v['income'] - v['expenses'], 2)  # Changed to subtraction
        }
        for k, v in sorted(monthly_data.items())
    ]

    # Format yearly data for charts
    yearly_chart_data = [
        {
            'year': k,
            'income': round(v['income'], 2),
            'expenses': round(v['expenses'], 2),
            'profit': round(v['income'] - v['expenses'], 2)  # Changed to subtraction
        }
        for k, v in sorted(yearly_data.items())
    ]

    project_based_report_data = []
    for k, v in project_based_data.items():
        if k is not None:
            project = conn.execute('SELECT name FROM projects WHERE id = ?', (k,)).fetchone()
            if project:
                project_based_report_data.append({
                    'project_name': project['name'],
                    'income': round(v['income'], 2),
                    'expenses': round(v['expenses'], 2),
                    'profit': round(v['income'] - v['expenses'], 2)  # Changed to subtraction
                })

    # forecasting report data
    today = datetime.today()
    next_month = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
    forecasting_data = {}
    for item in combined_data:
        date_obj = datetime.strptime(item['date'], '%Y-%m-%d')
        if date_obj >= today and date_obj < next_month:
            month_key = date_obj.strftime('%Y-%m')
            if month_key not in forecasting_data:
                forecasting_data[month_key] = {'income': 0, 'expenses': 0}
            
            # Check if this item is from income or expenses
            is_income = item in formatted_income
            if is_income:
                forecasting_data[month_key]['income'] += item['amount']
            else:
                forecasting_data[month_key]['expenses'] += item['amount']

    forecast_report = [
        {
            'month': k,
            'income': round(v['income'], 2),
            'expenses': round(v['expenses'], 2),
            'profit': round(v['income'] - v['expenses'], 2)  # Changed to subtraction
        }
        for k, v in sorted(forecasting_data.items())
    ]

    conn.close()

    return jsonify({
        'monthly_data': monthly_chart_data,
        'yearly_data': yearly_chart_data,
        'project_based_data': project_based_report_data,
        'forecast_report': forecast_report,
    })

@app.route('/reporting')
def reporting():
    return render_template('reporting.html')

@app.route('/project/<int:project_id>/delete', methods=['POST'])
def delete_project(project_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM projects WHERE id = ?', (project_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('projects'))

@app.route('/expense/<int:expense_id>/delete', methods=['POST'])
def delete_expense(expense_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM general_expenses WHERE id = ?', (expense_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('expenses'))

@app.route('/expense/<int:expense_id>/edit', methods=['GET', 'POST'])
def edit_expense(expense_id):
        conn = get_db_connection()
        expense = conn.execute('SELECT * FROM general_expenses WHERE id = ?', (expense_id,)).fetchone()
        if request.method == 'POST':
            type_ = request.form['type']
            date = request.form['date']
            amount = request.form['amount']
            currency = request.form['currency']
            conn.execute('UPDATE general_expenses SET type = ?, date = ?, amount = ?, currency = ? WHERE id = ?',
                         (type_, date, amount, currency, expense_id))
            conn.commit()
            conn.close()
            return redirect(url_for('expenses'))
        conn.close()
        return render_template('edit_expense.html', expense=expense)


@app.route('/project/<int:project_id>/add_task', methods=['POST'])
def add_task(project_id):
    title = request.form['title']
    description = request.form['description']
    due_date = request.form['due_date']
    assigned_user = request.form['assigned_user']

    conn = get_db_connection()
    conn.execute('INSERT INTO tasks (project_id, title, description, due_date, assigned_user) '
                'VALUES (?, ?, ?, ?, ?)',
                (project_id, title, description, due_date, assigned_user))
    conn.commit()
    conn.close()
    return redirect(url_for('project', project_id=project_id))

@app.route('/task/<int:task_id>/update_status', methods=['POST'])
def update_task_status(task_id):
    status = request.form['status']
    conn = get_db_connection()
    conn.execute('UPDATE tasks SET status = ? WHERE id = ?', (status, task_id))
    conn.commit()
    task = conn.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    conn.close()
    return redirect(url_for('project', project_id=task['project_id']))

@app.route('/api/project-tasks/<int:project_id>')
def get_project_tasks(project_id):
    conn = get_db_connection()
    tasks = conn.execute('SELECT * FROM tasks WHERE project_id = ?', (project_id,)).fetchall()
    conn.close()
    
    formatted_tasks = [{
        'id': task['id'],
        'title': task['title'],
        'description': task['description'],
        'due_date': task['due_date'],
        'status': task['status'],
        'assigned_user': task['assigned_user'],
    } for task in tasks]
    
    return jsonify(formatted_tasks)


@app.route('/task/<int:task_id>/delete', methods=['POST'])
def delete_task(task_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
    conn.commit()
    
    task = conn.execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
    conn.close()
    
    if task: # Check if task is not None
         return redirect(url_for('project', project_id=task['project_id']))
    else:
        return redirect(url_for('projects')) # if no task is found, go to the projects page



@app.route('/users')
def users():
    conn = get_db_connection()
    users = conn.execute('SELECT * FROM users').fetchall()
    conn.close()
    return render_template('users.html', users=users)

@app.route('/add_user', methods=['POST'])
def add_user():
    username = request.form['username']
    conn = get_db_connection()
    try:
        conn.execute('INSERT INTO users (username) VALUES (?)', (username,))
        conn.commit()
    except sqlite3.IntegrityError:
            pass # or perhaps handle the duplicate username
    conn.close()
    return redirect(url_for('users'))


@app.route('/user/<int:user_id>/delete', methods=['POST'])
def delete_user(user_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('users'))

@app.route('/api/users')
def get_users():
    conn = get_db_connection()
    users = conn.execute('SELECT id, username FROM users').fetchall()
    conn.close()
    
    formatted_users = [{
        'id': user['id'],
         'username': user['username']
    } for user in users]
    return jsonify(formatted_users)


@app.route('/tender-analysis')
def tender_analysis():
    return render_template('tender_analysis.html')

@app.route('/api/analyze-tender', methods=['POST'])
def analyze_tender():
    if request.method == 'POST':
      tender_text = request.form['tender_text']
      if not tender_text:
           return jsonify({"error": "Tender text is required"}), 400
      prompt = f"Analyze the following tender document: {tender_text}"
      analysis = gemini_request(prompt)
      return jsonify({'analysis': analysis})
    return jsonify({'error': 'Invalid method'}), 405


if __name__ == '__main__':
    app.run(debug=True)