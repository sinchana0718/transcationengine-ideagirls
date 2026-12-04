⚙️ Transaction Engine – Database Concurrency & Isolation Simulator

A Python Flask-based web application that demonstrates database transaction management, concurrency control, and transaction isolation levels through an interactive simulation.

📌 Overview

The Transaction Engine is designed to simulate how multiple database transactions interact with shared data and how isolation levels influence transaction execution.

The application demonstrates two concurrent transactions operating on shared database records ("X" and "Y"), allowing users to explore transaction commits, aborted transactions, and changes in database state.

✨ Features

- Transaction Management: Simulates multiple database transactions.
- Isolation Levels: Allows users to select an isolation mode.
- Concurrency Simulation: Demonstrates interactions between concurrent transactions.
- Commit & Abort Handling: Tracks successful and aborted transactions.
- Database State Tracking: Displays database values before and after transaction execution.
- Transaction Logs: Shows the execution status of individual transactions.
- Interactive Web Interface: Built using Flask and HTML.

🛠️ Tech Stack

Technology| Purpose
Python| Core programming language
Flask| Backend web framework
HTML| Frontend structure
Git & GitHub| Version control
Vercel| Deployment platform

📂 Project Structure

transactionengine/
│
├── app.py
├── txnengine.py
├── bank.py
├── engine.py
├── demo.py
├── index.html
├── requirements.txt
├── pytest.ini
│
└── templates/
    └── index.html

⚡ Getting Started

1. Clone the Repository

git clone https://github.com/sinchana0718/transcationengine-ideagir1s.git

2. Navigate to the Project Directory

cd transcationengine-ideagir1s

3. Create a Virtual Environment

python -m venv venv

4. Activate the Virtual Environment

Windows:

venv\Scripts\activate

5. Install Dependencies

pip install -r requirements.txt

6. Run the Application

python app.py

7. Open in Browser

Visit:

http://127.0.0.1:5000/

🔄 How It Works

1. The application initializes a database with two records: "X" and "Y".
2. The user selects a transaction isolation mode.
3. Two transactions are created using the initial database state.
4. Both transactions read and modify shared database records.
5. The transaction engine attempts to commit each transaction.
6. The application records whether each transaction commits or aborts.
7. The final database state and transaction logs are displayed.

📊 Example Scenario

Initial database state:

Record| Value
X| 100
Y| 100

Two transactions independently attempt to modify the records.

The application displays:

- Initial database values
- Final database values
- Total database value
- Transaction commit/abort status

The outcome depends on the selected isolation mode and the transaction engine's implementation.

🎯 Project Objectives

- Understand database transaction processing.
- Explore transaction isolation concepts.
- Demonstrate concurrency control.
- Understand transaction commit and abort operations.
- Build practical experience with Python and Flask.

🚀 Deployment

The application can be deployed using Vercel by connecting the GitHub repository and configuring the Flask application for deployment.

👩‍💻 Author

Sinchana Hitesh Kotyan

GitHub: "@sinchana0718" (https://github.com/sinchana0718)

---

⭐ If you find this project interesting, feel free to explore the repository!

Built with Python, Flask, and an interest in database systems.
