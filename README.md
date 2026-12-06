# Sari-Sari Store Inventory and Sales Tracker

A Python-based inventory and sales management application for a small Sari-Sari Store. It provides a graphical user interface (GUI) for managing products, recording sales, restocking inventory, monitoring low-stock products, and viewing daily sales reports.

## Project Overview

The Sari-Sari Store Tracker helps store owners organize inventory and monitor daily sales. The project uses Python and Tkinter, with separate modules for the graphical interface, inventory operations, and file handling.

## Features

- **Add Product** – Add products with names, prices, and starting stock.
- **View Products** – Display product names, prices, and stock quantities.
- **Record Sale** – Record sales and automatically deduct sold quantities from inventory.
- **Restock** – Add quantities to existing products.
- **Low-Stock Alerts** – Identify products with five or fewer items remaining.
- **Daily Sales Report** – Display the number of sales, total sales amount, and best-selling product for the current day.
- **Data Persistence** – Save product and sales records using text files.
- **Input Validation** – Handle invalid entries and prevent incorrect inventory operations.

## Technologies and Concepts

- **Python** – Main programming language.
- **Tkinter** – Graphical user interface.
- **Lists** – Store collections of sales records and low-stock results.
- **Tuples** – Store fixed menu options and return multiple values from functions.
- **Dictionaries** – Store product information and sales details.
- **Functions and Modules** – Organize program operations into reusable functions and separate files.
- **File Handling** – Read and write product and sales records.
- **Testing** – Check inventory operations and application behavior.

## Project Structure

```text
SariSariStore-Inventory-Tracker/
├── GUI.py
├── main.py
├── inventory.py
├── storage.py
├── test_tracker.py
├── README.md
├── screenshots/
│   ├── main_window.png
│   ├── product_added.png
│   ├── sale_recorded.png
│   ├── low_stock.png
│   └── daily_report.png
├── products.txt    (created when product data is saved)
└── sales.txt       (created when sales are recorded)
```

## Module Description

| File | Description |
|---|---|
| `GUI.py` | Provides the graphical interface and user interactions. |
| `main.py` | Contains the console-based version of the application. |
| `inventory.py` | Handles product operations, sales calculations, restocking, and inventory reports. |
| `storage.py` | Handles saving and loading product and sales records. |
| `test_tracker.py` | Contains automated test cases for the program. |

## Installation and Setup

### Requirements

- Python 3 installed on your computer.
- Tkinter available in your Python installation.

### 1. Clone the Repository

Replace `YOUR-USERNAME` with your GitHub username.

```bash
git clone https://github.com/YOUR-USERNAME/SariSariStore-Inventory-Tracker.git
```

### 2. Open the Project Folder

```bash
cd SariSariStore-Inventory-Tracker
```

### 3. Run the GUI Application

```bash
python GUI.py
```

To run the console version instead:

```bash
python main.py
```

## Running the Tests

Run the automated tests with:

```bash
python test_tracker.py
```

The test script checks normal operations, boundary conditions, invalid inputs, file handling, and data persistence.

**Recorded test result:** 13 of 13 tests passed in the tested project version. Run the tests again on your final submitted copy and update this result if necessary.

## Data Storage

The application uses two text files:

- `products.txt` – Stores product names, prices, and stock quantities.
- `sales.txt` – Stores the date, product name, quantity sold, and total sale amount.

The storage module reads existing records and saves changes so that information remains available when the application is reopened.

## Screenshots

Application screenshots should be placed in the `screenshots/` folder. They can demonstrate the main application window, product addition, recorded sales, low-stock alerts, and daily sales reports.

## Project Purpose

This project demonstrates Python programming concepts, including functions, lists, tuples, dictionaries, modular programming, file handling, input validation, error handling, and software testing. It was developed as part of a Software Development Laboratory Examination.

---

**Project:** Sari-Sari Store Inventory and Sales Tracker  
**Language:** Python  
**GUI Framework:** Tkinter  
**Storage:** Text Files
